"""FastAPI routes for HypeLens visual search (CLIP + optional web fallback)."""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, BackgroundTasks, Request
from fastapi.responses import JSONResponse
import os
import traceback
import time
import logging

from .pipeline import (
    find_similar_products,
    _load_model_once,
    _load_index_once,
    reset_index_cache,
    build_db_embeddings,
    build_faiss_index,
    web_visual_search,
    get_embedding,
    search_similar,
)
from .pipeline import MODEL_NAME, EMBEDDING_DIM
from .grounding_dino_sam2_detector import detect_objects, crop_object, get_dino_sam2_stats
import json
import numpy as np

# Cache for product metadata (id -> category)
_product_meta = None


def _load_product_meta() -> dict:
    global _product_meta
    if _product_meta is not None:
        return _product_meta
    try:
        catalog_path = os.path.join("data", "products.json")
        if os.path.exists(catalog_path):
            with open(catalog_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("products"), list):
                data = data["products"]
            meta = {}
            for p in data:
                try:
                    pid = str(p.get("id"))
                    cat = (p.get("category") or "").strip()
                    if pid and cat:
                        meta[pid] = cat
                except Exception:
                    continue
            _product_meta = meta
        else:
            _product_meta = {}
    except Exception:
        _product_meta = {}
    return _product_meta

logger = logging.getLogger(__name__)

router = APIRouter()
# Compatibility router for /api/v1 paths
router_v1 = APIRouter()

# Rebuild status (in-process)
_rebuild_status = {"running": False, "stage": None, "error": None}


@router.post("/search_by_image")
async def search_image(
    file: UploadFile = File(...),
    top_k: int = 10,
    category: str | None = Query(default=None),
    source: str = Query(default="auto", description="auto|local|web"),
):
    if not file:
        raise HTTPException(status_code=400, detail="No image file provided")
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty image file")
    if top_k < 1 or top_k > 50:
        raise HTTPException(status_code=400, detail="top_k must be between 1 and 50")

    if source == "local":
        result = find_similar_products(data, top_k=top_k, category=category)
        if result.get("status") == "error":
            raise HTTPException(status_code=500, detail=f"Search failed: {result.get('error')}")
        return JSONResponse(content=result)
    elif source == "web":
        try:
            results = web_visual_search(data, top_k=top_k)
            return JSONResponse(content={
                "status": "success",
                "total_results": len(results),
                "results": results,
                "source": "web",
            })
        except Exception as e:
            return JSONResponse(content={"status": "error", "error": str(e), "results": []})
    else:
        result = find_similar_products(data, top_k=top_k, category=category)
        if result.get("status") == "error":
            raise HTTPException(status_code=500, detail=f"Search failed: {result.get('error')}")
        if (result.get("status") == "success" and not result.get("results")) and os.getenv("ENABLE_WEB_FALLBACK") == "1":
            try:
                results = web_visual_search(data, top_k=top_k)
                return JSONResponse(content={
                    "status": "success",
                    "total_results": len(results),
                    "results": results,
                    "source": "web",
                })
            except Exception:
                pass
        return JSONResponse(content=result)


@router.get("/search_status")
async def search_status():
    try:
        _load_model_once()
        if not _rebuild_status["running"]:
            _load_index_once()
        artifacts = {
            "embeddings": os.path.exists(os.path.join("artifacts", "image_embeds.npy")),
            "id_map": os.path.exists(os.path.join("artifacts", "id_map.npy")),
            "index": os.path.exists(os.path.join("artifacts", "index.faiss")),
        }
        return {
            "status": "rebuilding" if _rebuild_status["running"] else "ready",
            "model": f"{MODEL_NAME} (laion2b)",
            "device": "CPU",
            "embedding_size": EMBEDDING_DIM,
            "artifacts": artifacts,
            "rebuild": _rebuild_status,
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def _do_rebuild():
    try:
        _rebuild_status.update({"running": True, "stage": "encoding", "error": None})
        build_db_embeddings()
        _rebuild_status.update({"stage": "indexing"})
        build_faiss_index()
        reset_index_cache()
        _rebuild_status.update({"stage": "done", "running": False})
    except Exception as e:
        _rebuild_status.update({"stage": "error", "error": f"{e}\n{traceback.format_exc()}", "running": False})


@router.post("/rebuild")
async def rebuild(background_tasks: BackgroundTasks):
    if _rebuild_status["running"]:
        raise HTTPException(status_code=409, detail="Rebuild already in progress")
    os.makedirs("artifacts", exist_ok=True)
    background_tasks.add_task(_do_rebuild)
    return {"status": "started", "rebuild": _rebuild_status}


# ==================== NEW YOLO ENDPOINTS ====================

@router.post("/detect-objects")
@router_v1.post("/detect-objects")
async def detect_objects_endpoint(
    file: UploadFile = File(...),
    confidence: float = Query(default=0.15, ge=0.0, le=1.0, description="Confidence threshold (lowered for better coverage)"),
    max_detections: int = Query(default=50, ge=1, le=100, description="Max objects to return")
):
    """
    PHASE 6: Detect objects using GroundingDINO + SAM2 (Fashion-Optimized Detection)
    
    Returns bounding boxes WITH CENTER POINTS for interactive dot UI.
    
    Frontend Usage:
    1. Upload image to this endpoint
    2. Receive array of objects with {bbox, center, class, confidence}
    3. Draw clickable dots at each object's center point
    4. When user taps dot → send bbox to /search-by-crop
    
    Optimized for:
    - i5 CPU (no GPU required)
    - Open-vocabulary fashion detection (text-prompted)
    - Higher confidence (0.35) for precision
    - Pixel-perfect segmentation (SAM2)
    - Phase 1 compliant (2 threads, <3GB RAM)
    """
    start_time = time.time()
    
    # Validation
    if not file:
        raise HTTPException(status_code=400, detail="No image file provided")
    
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400, 
            detail=f"File must be an image, got: {file.content_type}"
        )
    
    try:
        # Read file with size limit (10MB)
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Empty image file")
        
        if len(data) > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(
                status_code=413, 
                detail="Image too large (max 10MB)"
            )
        
        # Detect objects with GroundingDINO + SAM2
        objects = detect_objects(
            data, 
            confidence_threshold=confidence,
            max_detections=max_detections
        )
        
        processing_time = round((time.time() - start_time) * 1000, 2)
        
        logger.info(f"Detected {len(objects)} fashion items in {processing_time}ms")
        
        return JSONResponse(
            content={
                "status": "success",
                "total_objects": len(objects),
                "objects": objects,  # Each object has: {id, bbox: [x1,y1,x2,y2], center: [x,y], class, confidence}
                "processing_time_ms": processing_time,
                "model": "GroundingDINO + SAM2",
                "device": "cpu",
                "vocabulary": "open (text-prompted)",
                "instructions": {
                    "frontend": "Draw dots at object['center'] coordinates",
                    "on_tap": "Send object['bbox'] to /search-by-crop endpoint"
                }
            },
            headers={"X-Processing-Time-MS": str(processing_time)}
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        error_msg = str(e)
        logger.warning(f"Invalid input for object detection: {error_msg}")
        raise HTTPException(status_code=400, detail=f"Invalid image: {error_msg}")
    except Exception as e:
        error_msg = str(e)
        logger.error(f"GroundingDINO + SAM2 detection failed: {error_msg}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Detection failed: {error_msg}. Please ensure the image is valid."
        )


@router.get("/cache-stats")
@router_v1.get("/cache-stats")
async def get_cache_stats_endpoint():
    """
    PHASE 3: Get embedding cache statistics.
    
    Returns cache hits, misses, size, and hit rate percentage.
    Useful for monitoring cache effectiveness.
    """
    from .pipeline import get_embedding_cache_stats
    
    stats = get_embedding_cache_stats()
    
    return JSONResponse(
        content={
            "status": "success",
            **stats,
            "memory_per_embedding_bytes": 768 * 4,  # float32
            "estimated_cache_memory_mb": round((stats["cache_size"] * 768 * 4) / (1024 * 1024), 2)
        }
    )


@router.post("/cache-clear")
@router_v1.post("/cache-clear")
async def clear_cache_endpoint():
    """
    PHASE 3: Clear embedding cache.
    
    Useful for testing or freeing memory.
    Returns number of entries cleared.
    """
    from .pipeline import clear_embedding_cache
    
    cleared = clear_embedding_cache()
    
    return JSONResponse(
        content={
            "status": "success",
            "entries_cleared": cleared,
            "message": f"Cleared {cleared} cached embeddings"
        }
    )


@router.post("/search-by-crop")
@router_v1.post("/search-by-crop")
async def search_by_crop_endpoint(
    file: UploadFile = File(...),
    x1: int = Query(..., description="Top-left X coordinate"),
    y1: int = Query(..., description="Top-left Y coordinate"),
    x2: int = Query(..., description="Bottom-right X coordinate"),
    y2: int = Query(..., description="Bottom-right Y coordinate"),
    padding: int = Query(default=10, ge=0, le=50, description="Padding around bbox (pixels)"),
    top_k: int = Query(default=50, ge=1, le=100, description="Number of results to return"),
    min_similarity: float = Query(default=0.0, ge=0.0, le=1.0, description="Minimum similarity threshold"),
    use_cache: bool = Query(default=True, description="Enable embedding cache"),
    enable_fallback: bool = Query(default=True, description="Enable multi-level fallback system"),
    min_results: int = Query(default=5, ge=1, le=50, description="Minimum results before triggering fallback"),
    detected_class: str = Query(default=None, description="Detected object class for fallback (e.g., 'shirt', 'phone')")
):
    """
    PHASE 4: Myntra-Style Search with Multi-Level Fallback
    
    User taps a dot on detected object → Backend crops → CLIP embedding → FAISS search → Fallback if needed
    
    Phase 3 Enhancements:
    - Square padding + 224x224 resize (optimal CLIP input)
    - Blur detection for quality validation
    - Embedding caching (avoid re-embedding identical crops)
    - Result deduplication
    - Similarity threshold filtering
    
    Phase 4 Enhancements (NEW):
    - Multi-level fallback system (visual → category → text → popular)
    - Graceful degradation when visual search returns insufficient results
    - Smart result blending across multiple sources
    - Fallback metadata tracking
    
    Fallback Hierarchy:
    1. Visual Search (CLIP + FAISS) - Primary method
    2. Category Search - If visual returns < min_results
    3. Text Search - If category unavailable/insufficient
    4. Popular Products - Last resort
    
    Flow:
    1. Receive image + bbox coordinates from frontend
    2. Crop with square padding, resize to 224x224
    3. Check cache or generate CLIP ViT-L/14 embedding (768-dim)
    4. Search FAISS IndexFlatL2 for similar products
    5. If enable_fallback=true and results < min_results: trigger fallback
    6. Deduplicate and blend results from all sources
    7. Return top-K product IDs with similarity scores + fallback metadata
    
    This is the CORE of Myntra-style dot interaction with enhanced reliability.
    """
    start_time = time.time()
    
    # Validation
    if not file:
        raise HTTPException(status_code=400, detail="No image file provided")
    
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400, 
            detail=f"File must be an image, got: {file.content_type}"
        )
    
    # Validate bbox
    if x1 >= x2 or y1 >= y2:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid bbox: x1={x1}, y1={y1}, x2={x2}, y2={y2}. Must have x1<x2 and y1<y2."
        )
    
    try:
        # Read image
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Empty image file")
        
        if len(data) > 10 * 1024 * 1024:  # 10MB limit
            raise HTTPException(status_code=413, detail="Image too large (max 10MB)")
        
        logger.info(f"[PHASE 4] Crop search: bbox=[{x1},{y1},{x2},{y2}], padding={padding}, cache={use_cache}, fallback={enable_fallback}")
        
        # PHASE 3: Crop with advanced preprocessing (square padding + 224x224 resize)
        crop_start = time.time()
        bbox = [x1, y1, x2, y2]
        cropped_bytes = crop_object(data, bbox, padding=padding)
        crop_time = round((time.time() - crop_start) * 1000, 2)
        
        logger.info(f"[PHASE 3] Cropped & preprocessed in {crop_time}ms")
        
        # PHASE 3: Generate CLIP embedding with caching
        embed_start = time.time()
        embedding = get_embedding(cropped_bytes, use_cache=use_cache)
        embed_time = round((time.time() - embed_start) * 1000, 2)
        
        # Get cache stats
        from .pipeline import get_embedding_cache_stats, search_with_fallback
        cache_stats = get_embedding_cache_stats()
        was_cached = cache_stats["cache_hits"] > 0 and embed_time < 10  # Cached embeddings are very fast
        
        logger.info(f"[PHASE 3] Embedding generated in {embed_time}ms (cached: {was_cached})")
        
        # PHASE 4: FAISS search with multi-level fallback support
        search_start = time.time()
        
        if enable_fallback:
            # Use fallback system
            results, fallback_metadata = search_with_fallback(
                embedding=embedding,
                k=top_k,
                category=detected_class,
                min_similarity=min_similarity,
                min_results=min_results,
                enable_fallback=True
            )
            logger.info(f"[PHASE 4] Fallback search: used={fallback_metadata['fallback_used']}, levels={fallback_metadata['fallback_levels']}")
        else:
            # Phase 3 mode: visual-only search
            results = search_similar(
                embedding, 
                k=top_k,
                min_similarity=min_similarity,
                deduplicate=True
            )
            fallback_metadata = {
                "fallback_used": False,
                "fallback_levels": ["visual"],
                "sources": {"visual": len(results)},
                "total_before_dedup": len(results),
                "total_after_dedup": len(results)
            }
        
        search_time = round((time.time() - search_start) * 1000, 2)
        total_time = round((time.time() - start_time) * 1000, 2)
        
        logger.info(f"[PHASE 4] Search complete: {len(results)} results in {total_time}ms total")
        
        return JSONResponse(
            content={
                "status": "success",
                "total_results": len(results),
                "results": results,
                "bbox_used": bbox,
                "padding": padding,
                "performance": {
                    "crop_ms": crop_time,
                    "embedding_ms": embed_time,
                    "search_ms": search_time,
                    "total_ms": total_time,
                    "was_cached": was_cached
                },
                "cache_stats": cache_stats,
                "fallback": fallback_metadata,  # PHASE 4: NEW
                "model": {
                    "clip": "ViT-L-14 (laion2b)",
                    "embedding_dim": 768,
                    "index": "IndexFlatL2",
                    "preprocessing": "224x224 square padding"
                },
                "filters": {
                    "min_similarity": min_similarity,
                    "deduplication": True,
                    "fallback_enabled": enable_fallback,  # PHASE 4: NEW
                    "min_results_threshold": min_results  # PHASE 4: NEW
                }
            },
            headers={"X-Processing-Time-MS": str(total_time)}
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        error_msg = str(e)
        logger.warning(f"Invalid input for crop search: {error_msg}")
        raise HTTPException(status_code=400, detail=f"Invalid bbox or image: {error_msg}")
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Crop search failed: {error_msg}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Search failed: {error_msg}"
        )


@router.post("/visual-search")
@router_v1.post("/visual-search")
async def visual_search_endpoint(
    file: UploadFile = File(...),
    bbox: str = Query(default=None, description="Bounding box as 'x1,y1,x2,y2' (optional)"),
    top_k: int = Query(default=50, ge=1, le=100, description="Number of product IDs to return (optimized default: 50)"),
    category: str = Query(default=None, description="Optional category filter hint")
):
    """
    Visual search using OpenCLIP ViT-L/14 + FAISS IndexFlatL2.
    
    Returns list of product IDs with L2 similarity scores.
    
    Workflow:
    1. If bbox provided: crop object from image
    2. Generate CLIP embedding (768-dim ViT-L/14)
    3. Search FAISS IndexFlatL2 for similar embeddings
    4. Return top-K product IDs + scores
    
    Performance (i5 CPU):
    - Embedding generation: ~400-800ms
    - FAISS L2 search: ~20-40ms
    - Total: ~450-900ms per search
    
    Optimized for accuracy and CPU efficiency.
    """
    start_time = time.time()
    
    # Validation
    if not file:
        raise HTTPException(status_code=400, detail="No image file provided")
    
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400, 
            detail=f"File must be an image, got: {file.content_type}"
        )
    
    try:
        # Read file with size limit
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Empty image file")
        
        if len(data) > 10 * 1024 * 1024:  # 10MB
            raise HTTPException(status_code=413, detail="Image too large (max 10MB)")
        
        crop_time = 0
        embedding_start = time.time()
        
        # Crop if bbox provided
        if bbox:
            try:
                bbox_coords = [int(x.strip()) for x in bbox.split(",")]
                if len(bbox_coords) != 4:
                    raise ValueError("bbox must have 4 comma-separated values")
                
                crop_start = time.time()
                data = crop_object(data, bbox_coords, padding=10)
                crop_time = round((time.time() - crop_start) * 1000, 2)
                logger.debug(f"Cropped object in {crop_time}ms")
            except ValueError as e:
                raise HTTPException(status_code=400, detail=f"Invalid bbox: {str(e)}")
        
        # Generate CLIP embedding
        embedding = get_embedding(data)
        embedding_time = round((time.time() - embedding_start) * 1000, 2)
        
        # Search FAISS
        search_start = time.time()
        try:
            results = search_similar(embedding, k=top_k)
        except RuntimeError as e:
            # FAISS index not found - need to build it first
            if "index or id_map not found" in str(e).lower():
                raise HTTPException(
                    status_code=503,
                    detail="FAISS index not built yet. Please ask database team to populate products and run: python build_faiss_index.py"
                )
            raise
        search_time = round((time.time() - search_start) * 1000, 2)
        
        # Extract product IDs and scores
        # Optional simple category filtering using products.json
        product_ids = [r["product_id"] for r in results]
        similarity_scores = [r["score"] for r in results]
        if category:
            meta = _load_product_meta()
            cat_lower = category.strip().lower()
            filtered = []
            for pid, score in zip(product_ids, similarity_scores):
                pid_str = str(pid)
                prod_cat = meta.get(pid_str, "").lower()
                if prod_cat and (prod_cat == cat_lower or cat_lower in prod_cat):
                    filtered.append((pid, score))
            # Always apply filter, even if it results in empty results
            product_ids = [p for p, _ in filtered]
            similarity_scores = [s for _, s in filtered]
        
        total_time = round((time.time() - start_time) * 1000, 2)
        
        logger.info(
            f"Visual search complete: {len(product_ids)} results in {total_time}ms "
            f"(crop={crop_time}ms, embed={embedding_time}ms, search={search_time}ms)"
        )
        
        return JSONResponse(
            content={
                "status": "success",
                "product_ids": product_ids,
                "similarity_scores": similarity_scores,
                "total_results": len(product_ids),
                "category_hint": category,
                "model": f"CLIP {MODEL_NAME}",
                "embedding_dimension": int(embedding.shape[-1]) if hasattr(embedding, 'shape') else None,
                "performance": {
                    "total_ms": total_time,
                    "crop_ms": crop_time if bbox else 0,
                    "embedding_ms": embedding_time,
                    "search_ms": search_time
                }
            },
            headers={
                "X-Processing-Time-MS": str(total_time),
                "Cache-Control": "public, max-age=300"  # Cache for 5 min
            }
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Visual search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Visual search failed: {str(e)}")


@router.get("/detector-status")
@router.get("/yolo-status")  # Legacy endpoint for compatibility
async def detector_status():
    """Get detector model status, configuration, and capabilities."""
    try:
        stats = get_dino_sam2_stats()
        return JSONResponse(
            content={"status": "ready", **stats},
            headers={"Cache-Control": "public, max-age=60"}
        )
    except Exception as e:
        logger.error(f"Detector status check failed: {e}")
        return JSONResponse(
            content={"status": "error", "error": str(e)},
            status_code=503
        )


@router.get("/index-stats")
@router_v1.get("/index-stats")
async def index_stats():
    """Report current FAISS index statistics and catalog distribution.

    Returns:
        status: ready|error
        model: CLIP model name
        vector_count: number of vectors loaded
        embedding_dimension: dimension of each embedding
        categories: {category: count}
        image_embeddings_count: count of embeddings from images (approx)
        text_fallback_count: count of embeddings from text fallback
        artifacts: presence of required files
    """
    try:
        artifacts_dir = "artifacts"
        embeds_path = os.path.join(artifacts_dir, "image_embeds.npy")
        idmap_path = os.path.join(artifacts_dir, "id_map.npy")
        index_path = os.path.join(artifacts_dir, "index.faiss")

        artifacts = {
            "embeddings": os.path.exists(embeds_path),
            "id_map": os.path.exists(idmap_path),
            "index": os.path.exists(index_path),
        }

        vector_count = 0
        embedding_dim = None
        image_embeddings_count = 0
        text_fallback_count = 0

        if artifacts["embeddings"]:
            try:
                arr = np.load(embeds_path)
                vector_count = int(arr.shape[0])
                embedding_dim = int(arr.shape[1]) if arr.ndim == 2 else None
            except Exception:
                pass

        # Load catalog for category distribution & image/text split estimate
        categories: dict[str, int] = {}
        image_url_nonempty = 0
        text_fallback_possible = 0
        catalog_path = os.path.join("data", "products.json")
        if os.path.exists(catalog_path):
            try:
                with open(catalog_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and isinstance(data.get("products"), list):
                    data = data["products"]
                if isinstance(data, list):
                    for p in data:
                        if not isinstance(p, dict):
                            continue
                        cat = (p.get("category") or "").strip()
                        if cat:
                            categories[cat] = categories.get(cat, 0) + 1
                        img_url = (p.get("image_url") or p.get("image") or "").strip()
                        if img_url:
                            image_url_nonempty += 1
                        else:
                            text_fallback_possible += 1
            except Exception:
                pass

        # Heuristic: if all products have image_url, assume all embeddings are image-based
        if vector_count:
            if image_url_nonempty >= vector_count:
                image_embeddings_count = vector_count
                text_fallback_count = 0
            else:
                # Some may be text fallback
                image_embeddings_count = image_url_nonempty
                text_fallback_count = max(0, vector_count - image_embeddings_count)

        return JSONResponse(
            content={
                "status": "ready",
                "model": f"CLIP {MODEL_NAME}",
                "vector_count": vector_count,
                "embedding_dimension": embedding_dim,
                "categories": categories,
                "image_embeddings_count": image_embeddings_count,
                "text_fallback_count": text_fallback_count,
                "artifacts": artifacts,
            },
            headers={"Cache-Control": "public, max-age=30"}
        )
    except Exception as e:
        logger.error(f"Index stats failed: {e}")
        return JSONResponse(content={"status": "error", "error": str(e)}, status_code=500)

