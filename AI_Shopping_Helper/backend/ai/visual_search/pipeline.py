"""Pipeline utilities for CLIP visual search (moved from src/clip_pipeline)."""
from __future__ import annotations
import os
import gc
import time
import hashlib
import json
from io import BytesIO
from typing import List, Dict, Any, Optional, Tuple
from functools import lru_cache

import numpy as np
import faiss  # type: ignore
from PIL import Image
import torch
import open_clip
from .memory_utils import log_memory

# PHASE 1: CPU OPTIMIZATION - Limit threads to prevent overheating on i5
# Must be called before any torch operations
torch.set_num_threads(2)  # Use only 2 CPU cores

# Config
INDEX_PATH = os.getenv("CLIP_FAISS_INDEX", os.path.join("artifacts", "index.faiss"))
IDMAP_PATH = os.getenv("CLIP_ID_MAP", os.path.join("artifacts", "id_map.npy"))
MIN_SCORE = os.getenv("CLIP_MIN_SCORE")

# UPGRADED: OpenCLIP ViT-L/14 (768-dim) for better product similarity
# Optimized for CPU with laion2b pretrained weights
MODEL_NAME = os.getenv("CLIP_MODEL_NAME", "ViT-L-14")
PRETRAINED = os.getenv("CLIP_PRETRAINED", "laion2b_s32b_b82k")
EMBEDDING_DIM = 768  # ViT-L/14 output dimension

# PHASE 1: Memory optimization settings
MODEL_IDLE_TIMEOUT = 300  # 5 minutes
_last_model_use = None

# PHASE 1: Global singleton instances (loaded once, reused forever)
_device = torch.device("cpu")
_model = None
_preprocess = None
_index = None
_idmap = None

# PHASE 3: Embedding cache (avoid re-embedding identical crops)
# LRU cache with max 1000 entries (~3MB for 768-dim float32 embeddings)
_embedding_cache: Dict[str, np.ndarray] = {}
_cache_hits = 0
_cache_misses = 0
MAX_CACHE_SIZE = 1000

# PHASE 1: Reusable embedding buffer (prevents repeated allocations)
_embedding_buffer = np.zeros((1, EMBEDDING_DIM), dtype=np.float32)


def _load_model_once():
    """PHASE 1: Global singleton model loader - loads ONCE, reuses forever."""
    global _model, _preprocess, _last_model_use
    
    # Update last use time
    _last_model_use = time.time()
    
    if _model is None or _preprocess is None:
        print(f"[PHASE 1] Loading OpenCLIP model: {MODEL_NAME} ({PRETRAINED})")
        print(f"[PHASE 1] CPU threads limited to: {torch.get_num_threads()}")
        
        model, _, preprocess = open_clip.create_model_and_transforms(
            MODEL_NAME, 
            pretrained=PRETRAINED, 
            device=_device,
            precision='fp32',  # Full precision for CPU
            cache_dir=os.getenv("CLIP_CACHE_DIR", None)
        )
        model.eval()
        
        # PHASE 1: Disable gradient computation (saves RAM, speeds inference)
        for param in model.parameters():
            param.requires_grad = False
        
        _model, _preprocess = model, preprocess
        print(f"✅ [PHASE 1] OpenCLIP ViT-L/14 loaded (768-dim, singleton mode)")


def _check_and_unload_idle_model():
    """PHASE 1: Unload model if idle for too long to free memory."""
    global _model, _preprocess, _last_model_use
    
    if _model is not None and _last_model_use is not None:
        idle_time = time.time() - _last_model_use
        if idle_time > MODEL_IDLE_TIMEOUT:
            print(f"[PHASE 1] Unloading idle CLIP model (idle for {idle_time:.0f}s)")
            _model = None
            _preprocess = None
            free_memory()
            return True
    return False


def free_memory():
    """PHASE 1: Aggressive memory cleanup to prevent RAM buildup."""
    gc.collect()
    # Safe on CPU-only systems (no-op if CUDA unavailable)
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def _load_index_once():
    global _index, _idmap
    if _index is None:
        if not os.path.exists(INDEX_PATH) or not os.path.exists(IDMAP_PATH):
            raise RuntimeError("CLIP index or id_map not found. Build artifacts first.")
        _index = faiss.read_index(INDEX_PATH)
        _idmap = np.load(IDMAP_PATH, allow_pickle=True)


def reset_index_cache() -> None:
    global _index, _idmap
    _index = None
    _idmap = None


def _compute_image_hash(image_bytes: bytes) -> str:
    """
    PHASE 3: Compute SHA256 hash of image bytes for caching.
    
    Args:
        image_bytes: Raw image bytes
    
    Returns:
        Hex string hash (64 chars)
    """
    return hashlib.sha256(image_bytes).hexdigest()


def get_embedding_cache_stats() -> Dict[str, Any]:
    """
    PHASE 3: Get embedding cache statistics.
    
    Returns:
        Cache hits, misses, size, hit rate
    """
    global _cache_hits, _cache_misses
    
    total_requests = _cache_hits + _cache_misses
    hit_rate = (_cache_hits / total_requests * 100) if total_requests > 0 else 0.0
    
    return {
        "cache_size": len(_embedding_cache),
        "max_cache_size": MAX_CACHE_SIZE,
        "cache_hits": _cache_hits,
        "cache_misses": _cache_misses,
        "total_requests": total_requests,
        "hit_rate_percent": round(hit_rate, 2)
    }


def clear_embedding_cache() -> int:
    """
    PHASE 3: Clear embedding cache.
    
    Returns:
        Number of entries cleared
    """
    global _embedding_cache, _cache_hits, _cache_misses
    
    size = len(_embedding_cache)
    _embedding_cache.clear()
    _cache_hits = 0
    _cache_misses = 0
    
    return size


def get_embedding(image_bytes: bytes, use_cache: bool = True) -> np.ndarray:
    """
    PHASE 3: Generate CLIP embedding with caching and memory optimization.
    
    Args:
        image_bytes: Image data
        use_cache: Enable cache lookup (default: True)
    
    Returns:
        768-dim normalized embedding
    """
    global _cache_hits, _cache_misses, _embedding_cache
    
    # PHASE 3: Check cache first
    if use_cache:
        img_hash = _compute_image_hash(image_bytes)
        
        if img_hash in _embedding_cache:
            _cache_hits += 1
            return _embedding_cache[img_hash]
        else:
            _cache_misses += 1
    
    # Cache miss or cache disabled - compute embedding
    _load_model_once()
    log_memory("[CLIP before embedding]")
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    
    # PHASE 1: Limit image size to reduce memory usage
    # PHASE 3: Already optimized to 224x224 in crop_object, but handle general case
    MAX_SIZE = 1024
    if max(image.size) > MAX_SIZE:
        scale = MAX_SIZE / max(image.size)
        new_size = (int(image.size[0] * scale), int(image.size[1] * scale))
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    # PHASE 1: Use no_grad context to prevent gradient graph creation
    with torch.no_grad():
        image_tensor = _preprocess(image).unsqueeze(0).to(_device)
        image_features = _model.encode_image(image_tensor)
        normalized = image_features / image_features.norm(p=2, dim=-1, keepdim=True)
        
        # PHASE 1: Convert to numpy immediately, clean tensors
        result = normalized.cpu().numpy().astype("float32")
    
    # PHASE 3: Store in cache (LRU eviction if full)
    if use_cache:
        if len(_embedding_cache) >= MAX_CACHE_SIZE:
            # Simple LRU: remove oldest entry (first in dict)
            oldest_key = next(iter(_embedding_cache))
            del _embedding_cache[oldest_key]
        
        _embedding_cache[img_hash] = result
    
    # PHASE 1: Aggressive cleanup
    del image, image_tensor, image_features, normalized
    free_memory()
    log_memory("[CLIP after embedding]")
    
    return result


def get_text_embeddings(labels: list[str]) -> np.ndarray:
    """Encode a list of text labels using the same CLIP model.

    Returns a float32 numpy array of shape (len(labels), d) normalized per row.
    """
    _load_model_once()
    tokenizer = open_clip.get_tokenizer(MODEL_NAME)
    with torch.no_grad():
        tokens = tokenizer(labels)
        text_features = _model.encode_text(tokens)
        normalized = text_features / text_features.norm(p=2, dim=-1, keepdim=True)
    result = normalized.cpu().numpy().astype("float32")
    del tokens, text_features, normalized
    gc.collect()
    return result


def search_similar(
    embedding: np.ndarray, 
    k: int = 50,
    category_filter: Optional[str] = None,
    min_similarity: float = 0.0,
    deduplicate: bool = True
) -> List[Dict[str, Any]]:
    """
    PHASE 3: Enhanced visual search with category filtering and deduplication.
    
    Takes a CLIP embedding and returns matching product IDs using FAISS IndexFlatL2.
    
    Args:
        embedding: 768-dim CLIP ViT-L/14 embedding vector (normalized)
        k: Number of results to return (default 50, optimized for CPU)
        category_filter: Optional category to filter results
        min_similarity: Minimum similarity threshold (0.0-1.0)
        deduplicate: Remove duplicate product IDs (default: True)
    
    Returns:
        List of {"product_id": int, "score": float, "l2_distance": float} 
        sorted by similarity (L2 distance)
        Lower L2 distance = more similar
        
    Performance: approx 10-30ms on CPU with IndexFlatL2
    """
    _load_index_once()
    log_memory("[FAISS L2 search start]")
    
    # PHASE 3: Request more results if deduplication enabled (to compensate for removals)
    search_k = k * 2 if deduplicate else k
    
    # FAISS search with L2 distance metric
    # Lower distance = more similar (opposite of cosine similarity)
    distances, indices = _index.search(embedding, search_k)
    log_memory("[FAISS L2 search end]")
    
    results: List[Dict[str, Any]] = []
    seen_products: set = set()  # For deduplication
    min_score_val: float | None = min_similarity if min_similarity > 0 else None
    
    if MIN_SCORE:
        try:
            config_min = float(MIN_SCORE)
            if min_score_val is None or config_min > min_score_val:
                min_score_val = config_min
        except ValueError:
            pass
    
    # Convert FAISS results to product IDs
    # With L2 distance, convert to similarity score (inverse)
    for dist, idx in zip(distances[0], indices[0]):
        if idx == -1 or idx >= len(_idmap):
            continue
        
        # PHASE 5: Handle both string and integer product IDs
        pid_raw = _idmap[idx]
        
        # Skip deleted entries
        if pid_raw == "__DELETED__":
            continue
        
        # Try to convert to int (original products.json), keep as string if fails
        try:
            pid = int(pid_raw)
        except (ValueError, TypeError):
            pid = str(pid_raw)
        
        # PHASE 3: Deduplication
        if deduplicate and pid in seen_products:
            continue
        
        # Convert L2 distance to similarity score: score = 1 / (1 + distance)
        # This gives higher scores for closer matches
        similarity_score = 1.0 / (1.0 + float(dist))
        
        # Apply minimum score threshold if set
        if min_score_val is not None and similarity_score < min_score_val:
            continue
        
        results.append({
            "product_id": pid,
            "score": similarity_score,
            "l2_distance": float(dist)
        })
        
        seen_products.add(pid)
        
        # Stop if we have enough results
        if len(results) >= k:
            break
    
    # Sort by similarity score (highest first)
    results.sort(key=lambda x: x["score"], reverse=True)
    
    # OPTIMIZATION: Clean up
    gc.collect()
    
    return results[:k]  # Return only requested number


# ============================================================================
# PHASE 4: MULTI-LEVEL FALLBACK SYSTEM
# ============================================================================

def _load_products_data() -> List[Dict[str, Any]]:
    """Load products from JSON file for fallback searches."""
    products_path = os.path.join("data", "products.json")
    if not os.path.exists(products_path):
        return []
    
    with open(products_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        return data.get("products", [])


def search_by_category(category: str, k: int = 20) -> List[Dict[str, Any]]:
    """
    PHASE 4: Fallback Level 2 - Category-based search.
    
    Returns products matching the detected object category.
    Used when visual search returns insufficient results.
    
    Args:
        category: Product category (e.g., "Shirt", "TShirt", "Shoes")
        k: Number of results to return
    
    Returns:
        List of {"product_id": int, "score": float, "source": "category"}
    """
    products = _load_products_data()
    if not products:
        return []
    
    # Normalize category for matching
    category_normalized = category.lower().strip()
    
    results = []
    for product in products:
        product_category = product.get("category", "").lower().strip()
        
        # Exact or partial match
        if category_normalized in product_category or product_category in category_normalized:
            results.append({
                "product_id": product["id"],
                "score": 0.4,  # Lower than visual match, higher than text fallback
                "source": "category",
                "category": product.get("category")
            })
    
    return results[:k]


def search_by_text(query: str, k: int = 20) -> List[Dict[str, Any]]:
    """
    PHASE 4: Fallback Level 3 - Text-based search.
    
    Simple keyword matching in product names and descriptions.
    Used when category search is unavailable or insufficient.
    
    Args:
        query: Search text (category name or description)
        k: Number of results to return
    
    Returns:
        List of {"product_id": int, "score": float, "source": "text"}
    """
    products = _load_products_data()
    if not products:
        return []
    
    query_normalized = query.lower().strip()
    query_words = set(query_normalized.split())
    
    results = []
    for product in products:
        # Search in name, description, category, brand
        searchable_text = " ".join([
            product.get("product_name", ""),
            product.get("description", ""),
            product.get("category", ""),
            product.get("brand", "")
        ]).lower()
        
        # Calculate simple word overlap score
        text_words = set(searchable_text.split())
        overlap = len(query_words & text_words)
        
        if overlap > 0:
            # Score based on word overlap (0.1 - 0.3 range)
            score = min(0.1 + (overlap * 0.05), 0.3)
            results.append({
                "product_id": product["id"],
                "score": score,
                "source": "text",
                "matched_words": overlap
            })
    
    # Sort by score descending
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:k]


def get_popular_products(k: int = 10) -> List[Dict[str, Any]]:
    """
    PHASE 4: Fallback Level 4 - Popular products (last resort).
    
    Returns top products sorted by price (assuming higher price = popular).
    Used as absolute last resort when all other methods fail.
    
    Args:
        k: Number of results to return
    
    Returns:
        List of {"product_id": int, "score": float, "source": "popular"}
    """
    products = _load_products_data()
    if not products:
        return []
    
    # Sort by price descending (premium products first)
    sorted_products = sorted(
        products, 
        key=lambda p: p.get("price", 0), 
        reverse=True
    )
    
    results = []
    for i, product in enumerate(sorted_products[:k]):
        # Score decreases with rank (0.05 - 0.15 range)
        score = max(0.15 - (i * 0.01), 0.05)
        results.append({
            "product_id": product["id"],
            "score": score,
            "source": "popular",
            "price": product.get("price")
        })
    
    return results


def search_with_fallback(
    embedding: np.ndarray,
    k: int = 50,
    category: Optional[str] = None,
    min_similarity: float = 0.0,
    min_results: int = 5,
    enable_fallback: bool = True
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    PHASE 4: Multi-level fallback search system.
    
    Tries visual search first, then falls back to category/text/popular if needed.
    
    Fallback Hierarchy:
    1. Visual search (CLIP + FAISS) - Primary method
    2. Category search - If visual returns < min_results
    3. Text search - If category unavailable/insufficient
    4. Popular products - Last resort
    
    Args:
        embedding: CLIP embedding for visual search
        k: Target number of results
        category: Detected object category (for fallback)
        min_similarity: Minimum similarity threshold for visual results
        min_results: Minimum results needed before triggering fallback
        enable_fallback: Enable fallback system (default: True)
    
    Returns:
        Tuple of (results, metadata)
        - results: Combined and deduplicated results from all levels
        - metadata: {"fallback_used": bool, "fallback_levels": [str], "sources": dict}
    """
    all_results = []
    fallback_levels_used = []
    sources_count = {"visual": 0, "category": 0, "text": 0, "popular": 0}
    
    # Level 1: Visual Search (Primary)
    visual_results = search_similar(
        embedding=embedding,
        k=k,
        min_similarity=min_similarity,
        deduplicate=True
    )
    
    # Mark visual results
    for result in visual_results:
        result["source"] = "visual"
    
    all_results.extend(visual_results)
    sources_count["visual"] = len(visual_results)
    fallback_levels_used.append("visual")
    
    # Check if fallback needed
    if enable_fallback and len(visual_results) < min_results:
        needed = min_results - len(visual_results)
        
        # Level 2: Category Search
        if category:
            category_results = search_by_category(category, k=needed * 2)
            all_results.extend(category_results)
            sources_count["category"] = len(category_results)
            if category_results:
                fallback_levels_used.append("category")
        
        # Level 3: Text Search (if still insufficient)
        if len(all_results) < min_results and category:
            text_results = search_by_text(category, k=needed * 2)
            all_results.extend(text_results)
            sources_count["text"] = len(text_results)
            if text_results:
                fallback_levels_used.append("text")
        
        # Level 4: Popular Products (last resort)
        if len(all_results) < min_results:
            popular_results = get_popular_products(k=min_results)
            all_results.extend(popular_results)
            sources_count["popular"] = len(popular_results)
            if popular_results:
                fallback_levels_used.append("popular")
    
    # Deduplicate across all sources (keep highest score)
    seen_products = {}
    for result in all_results:
        pid = result["product_id"]
        if pid not in seen_products or result["score"] > seen_products[pid]["score"]:
            seen_products[pid] = result
    
    # Convert back to list and sort by score
    final_results = list(seen_products.values())
    final_results.sort(key=lambda x: x["score"], reverse=True)
    
    # Metadata
    metadata = {
        "fallback_used": len(fallback_levels_used) > 1,
        "fallback_levels": fallback_levels_used,
        "sources": sources_count,
        "total_before_dedup": len(all_results),
        "total_after_dedup": len(final_results)
    }
    
    return final_results[:k], metadata


# ============================================================================
# DEPRECATED: Old functions that mix responsibilities
# These are kept for backward compatibility with old endpoints
# New code should use /visual-search endpoint which returns only IDs
# ============================================================================

def find_similar_products(image_bytes: bytes, top_k: int = 10, category: Optional[str] = None) -> Dict[str, Any]:
    """
    DEPRECATED: This function mixes visual search with database queries.
    
    For new code, use:
    1. get_embedding() -> to get the embedding
    2. search_similar() -> to get product IDs
    3. Database team's API -> to get product details
    
    This function is kept only for backward compatibility with /search_by_image endpoint.
    """
    try:
        # Generate embedding
        embedding = get_embedding(image_bytes)
        
        # Search FAISS - just return IDs
        k = min(top_k * 5, 500) if category else top_k
        results = search_similar(embedding, k=k)
        
        # Extract just the IDs
        product_ids = [r["product_id"] for r in results]
        scores = {r["product_id"]: r["score"] for r in results}
        
        # Return IDs only - database team should handle the rest
        return {
            "status": "success",
            "product_ids": product_ids[:top_k],
            "scores": scores,
            "total_results": len(product_ids),
            "note": "DEPRECATED: Use /visual-search endpoint for proper separation"
        }
    except Exception as e:
        return {"status": "error", "error": str(e), "product_ids": []}


# ============================================================================
# INDEX BUILDING - Your Responsibility
# ============================================================================
# These functions build the FAISS index from product images.
# They MUST access the database to get image URLs, but this is different from
# the search workflow. Index building is a one-time/periodic task.
# ============================================================================

# Build helpers
from PIL import Image
import requests
from io import BytesIO
try:
    from backend.database.db_connection import DatabaseConnection  # optional until DB ready
except ImportError:  # allow JSON fallback when DB layer absent
    DatabaseConnection = None  # type: ignore

IMAGES_DIR = os.path.join("images")
EMBEDS_OUT = os.path.join("artifacts", "image_embeds.npy")
IDMAP_OUT = os.path.join("artifacts", "id_map.npy")
BATCH = int(os.getenv("CLIP_BUILD_BATCH", "16"))
LIMIT_ENV = os.getenv("CLIP_LIMIT")
CACHE = os.getenv("CLIP_CACHE_IMAGES", "0") == "1"


def _open_image(src: str):
    if os.path.exists(src):
        try:
            return Image.open(src).convert("RGB")
        except Exception:
            return None
    if src.startswith("http://") or src.startswith("https://"):
        try:
            resp = requests.get(src, timeout=15)
            resp.raise_for_status()
            return Image.open(BytesIO(resp.content)).convert("RGB")
        except Exception:
            return None
    maybe = os.path.join(IMAGES_DIR, src)
    if os.path.exists(maybe):
        try:
            return Image.open(maybe).convert("RGB")
        except Exception:
            return None
    return None


def build_db_embeddings():
    """
    Build CLIP embeddings from product images in database.
    
    YOUR RESPONSIBILITY: Building the FAISS index
    
    This function:
    1. Queries database for product image URLs (index building only)
    2. Downloads/loads product images
    3. Generates CLIP embeddings for each image
    4. Saves embeddings and ID mapping to disk
    
    This is separate from the search workflow. Index building needs DB access
    to get image URLs, but search should only return IDs.
    
    Performance: Processes images in batches of 16 (configurable)
    """
    os.makedirs(os.path.dirname(EMBEDS_OUT), exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    
    if DatabaseConnection is None:
        raise RuntimeError("DatabaseConnection not available. Use build_json_embeddings() instead.")
    db = DatabaseConnection()
    db.connect()
    
    limit_clause = ""
    if LIMIT_ENV:
        try:
            limit = int(LIMIT_ENV)
            limit_clause = f" LIMIT {limit}"
        except ValueError:
            pass
    
    # Query database for product images
    rows = db.execute_query(
        f"""
        SELECT id, image_url FROM products
        WHERE image_url IS NOT NULL AND TRIM(image_url) <> ''
        {limit_clause}
        """
    )
    
    model, _, preprocess = open_clip.create_model_and_transforms(
        MODEL_NAME, 
        pretrained=PRETRAINED, 
        device="cpu"
    )
    model.eval()

    def encode_batch(tensors):
        """Batch encode images for efficiency"""
        with torch.no_grad():
            feats = model.encode_image(torch.stack(tensors))
            feats = feats / feats.norm(dim=-1, keepdim=True)
            result = feats.cpu().numpy().astype("float32")
            # OPTIMIZATION: Clean up
            del feats
            gc.collect()
            return result

    ids = []
    batch = []
    all_embeds = []
    
    for r in rows:
        pid = str(r["id"]) if isinstance(r, dict) else str(r[0])
        url = r["image_url"] if isinstance(r, dict) else r[1]
        img = _open_image(url)
        
        if img is None:
            cache_path = os.path.join(IMAGES_DIR, f"{pid}.jpg")
            if os.path.exists(cache_path):
                try:
                    img = Image.open(cache_path).convert("RGB")
                except Exception:
                    img = None
        else:
            if CACHE:
                try:
                    img.save(os.path.join(IMAGES_DIR, f"{pid}.jpg"), format="JPEG")
                except Exception:
                    pass
        
        if img is None:
            continue
        
        try:
            # OPTIMIZATION: Limit image size
            MAX_SIZE = 512  # Smaller for index building
            if max(img.size) > MAX_SIZE:
                scale = MAX_SIZE / max(img.size)
                new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            
            tensor = preprocess(img)
            batch.append(tensor)
            ids.append(pid)
            
            if len(batch) >= BATCH:
                all_embeds.append(encode_batch(batch))
                batch.clear()
                # OPTIMIZATION: Periodic cleanup
                if len(all_embeds) % 10 == 0:
                    gc.collect()
        except Exception:
            continue
    
    # Process remaining batch
    if batch:
        all_embeds.append(encode_batch(batch))
    
    if not all_embeds:
        db.disconnect()
        return
    
    # Combine all embeddings
    E = np.vstack(all_embeds).astype("float32")
    np.save(EMBEDS_OUT, E)
    np.save(IDMAP_OUT, np.array(ids, dtype=object))
    db.disconnect()
    
    # OPTIMIZATION: Final cleanup
    del all_embeds, E, model
    gc.collect()
    
    print(f"✅ Built embeddings for {len(ids)} products")


def build_json_embeddings(json_path: str = os.path.join("data", "products.json")):
    """Build embeddings directly from a JSON catalog when DB is not ready.

    JSON format expected: list[ {"id": <str|int>, "image_url": <url or path>} ]
    Only entries with valid image_url will be processed.
    """
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Catalog JSON not found: {json_path}")

    os.makedirs(os.path.dirname(EMBEDS_OUT), exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)

    import json
    with open(json_path, "r", encoding="utf-8") as f:
        try:
            products = json.load(f)
        except Exception as e:
            raise RuntimeError(f"Failed parsing JSON catalog: {e}")

    # Allow either a raw list or an object with 'products' key
    if isinstance(products, dict):
        if "products" in products and isinstance(products["products"], list):
            products = products["products"]

    # Collect usable entries; include text fallback when image is missing
    rows = []
    for p in products:
        if not isinstance(p, dict):
            continue
        pid = p.get("id")
        url = p.get("image_url") or p.get("image")
        title = p.get("product_name") or p.get("name") or p.get("title")
        if not title:
            # fall back to short description snippet if available
            desc = p.get("description")
            if isinstance(desc, str) and desc.strip():
                title = desc.strip()[:128]
        if pid is None:
            continue
        rows.append({"id": pid, "image_url": url, "text": title})

    if not rows:
        raise RuntimeError("No valid products with image_url found in JSON catalog")

    model, _, preprocess = open_clip.create_model_and_transforms(
        MODEL_NAME,
        pretrained=PRETRAINED,
        device="cpu"
    )
    model.eval()
    tokenizer = open_clip.get_tokenizer(MODEL_NAME)

    def encode_batch(tensors):
        with torch.no_grad():
            feats = model.encode_image(torch.stack(tensors))
            feats = feats / feats.norm(dim=-1, keepdim=True)
            result = feats.cpu().numpy().astype("float32")
            del feats
            gc.collect()
            return result

    ids = []
    batch = []
    all_embeds = []

    for r in rows:
        pid = str(r["id"])
        url = r.get("image_url")
        img = _open_image(url) if url else None
        if img is not None:
            try:
                MAX_SIZE = 512
                if max(img.size) > MAX_SIZE:
                    scale = MAX_SIZE / max(img.size)
                    new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
                    img = img.resize(new_size, Image.Resampling.LANCZOS)
                tensor = preprocess(img)
                batch.append(tensor)
                ids.append(pid)
                if len(batch) >= BATCH:
                    all_embeds.append(encode_batch(batch))
                    batch.clear()
                    if len(all_embeds) % 10 == 0:
                        gc.collect()
                continue
            except Exception:
                pass
        # Fallback: encode text title if image missing/unloadable
        text = r.get("text")
        if isinstance(text, str) and text.strip():
            try:
                tok = tokenizer([text])
                with torch.no_grad():
                    feats = model.encode_text(tok)
                    feats = feats / feats.norm(dim=-1, keepdim=True)
                    result = feats.cpu().numpy().astype("float32")
                all_embeds.append(result)
                ids.append(pid)
                # cleanup
                del tok, feats
                gc.collect()
            except Exception:
                continue

    if batch:
        all_embeds.append(encode_batch(batch))

    if not all_embeds:
        raise RuntimeError("No embeddings produced from JSON catalog")

    E = np.vstack(all_embeds).astype("float32")
    np.save(EMBEDS_OUT, E)
    np.save(IDMAP_OUT, np.array(ids, dtype=object))

    del all_embeds, E, model
    gc.collect()
    print(f"✅ Built JSON embeddings for {len(ids)} products")


def build_faiss_index():
    """
    Build FAISS index from pre-computed embeddings using L2 distance.
    
    UPGRADED: Uses IndexFlatL2 (Euclidean distance) for better accuracy
    Optimized for CPU with float32 precision
    
    Performance: approx 20-40ms search time on CPU for up to 10K products
    """
    if not os.path.exists(EMBEDS_OUT):
        raise RuntimeError("Embeddings not found. Run build_json_embeddings first.")
    
    import faiss  # type: ignore
    
    E = np.load(EMBEDS_OUT)
    
    print(f"Building FAISS IndexFlatL2 for {E.shape[0]} products, {E.shape[1]}-dim embeddings")
    
    # Create L2 (Euclidean distance) index
    # Better for normalized embeddings and production use
    index = faiss.IndexFlatL2(E.shape[1])
    index.add(E)
    
    faiss.write_index(index, INDEX_PATH)
    
    # OPTIMIZATION: Cleanup
    del E
    gc.collect()
    
    print(f"✅ Built FAISS IndexFlatL2: {INDEX_PATH} ({index.ntotal} vectors)")


# Web fallback
from .web import visual_search_web


def web_visual_search(image_bytes: bytes, top_k: int = 10) -> List[Dict[str, Any]]:
    return visual_search_web(image_bytes, top_k=top_k)
