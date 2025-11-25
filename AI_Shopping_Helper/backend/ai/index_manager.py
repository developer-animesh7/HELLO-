"""
PHASE 5: FAISS Index Manager
Database-agnostic incremental indexing system for CLIP embeddings.

Responsibilities:
- Add product embeddings incrementally
- Update existing embeddings
- Soft delete products from index
- Rebuild entire index
- Maintain product_id ↔ faiss_vector_id mapping
- Auto-save index to disk
- Thread-safe operations

Does NOT handle:
- Database CRUD operations
- Product storage
- Image storage
- Admin authentication
"""
from __future__ import annotations
import os
import time
import threading
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
import json

import numpy as np
import faiss
from PIL import Image
import requests
from io import BytesIO

from .visual_search.pipeline import (
    get_embedding,
    _load_model_once,
    INDEX_PATH,
    IDMAP_PATH,
    EMBEDDING_DIM
)

# Configuration
AUTO_SAVE_INTERVAL = int(os.getenv("INDEX_AUTO_SAVE_INTERVAL", "10"))  # Save after N additions
MAX_RETRIES = 3
REQUEST_TIMEOUT = 10  # seconds for image download

# Thread-safe lock for index operations
_index_lock = threading.Lock()

# In-memory mapping: product_id → faiss_index_position
_product_mapping: Dict[str, int] = {}  # {product_id: faiss_idx}
_deleted_products: set = set()  # Soft-deleted product IDs

# Index modification counters
_additions_since_save = 0
_index_version = 0


@dataclass
class IndexStats:
    """Index health metrics."""
    total_products: int
    active_products: int
    deleted_products: int
    index_version: int
    last_save_time: Optional[datetime]
    additions_since_save: int
    index_size_mb: float
    mapping_entries: int


class IndexManager:
    """
    PHASE 5: FAISS Index Manager
    
    Handles incremental updates to FAISS index without requiring full rebuilds.
    Thread-safe and database-agnostic.
    """
    
    def __init__(self):
        self.index: Optional[faiss.Index] = None
        self.id_map: Optional[np.ndarray] = None
        self.last_save_time: Optional[datetime] = None
        self._initialize()
    
    def _initialize(self):
        """Load existing index or create new one."""
        global _product_mapping, _deleted_products, _index_version
        
        if os.path.exists(INDEX_PATH) and os.path.exists(IDMAP_PATH):
            print(f"[PHASE 5] Loading existing FAISS index from {INDEX_PATH}")
            self.index = faiss.read_index(INDEX_PATH)
            self.id_map = np.load(IDMAP_PATH, allow_pickle=True)
            
            # Rebuild product mapping from id_map
            _product_mapping = {}
            for idx, product_id in enumerate(self.id_map):
                if product_id != "__DELETED__":
                    _product_mapping[str(product_id)] = idx
            
            print(f"✅ [PHASE 5] Loaded index: {self.index.ntotal} vectors, {len(_product_mapping)} active products")
        else:
            print(f"[PHASE 5] Creating new FAISS index (L2 distance, {EMBEDDING_DIM}-dim)")
            self.index = faiss.IndexFlatL2(EMBEDDING_DIM)
            self.id_map = np.array([], dtype=object)
            _product_mapping = {}
            print(f"✅ [PHASE 5] New index created")
        
        self.last_save_time = datetime.now()
        _index_version = int(time.time())
    
    def add_product(
        self, 
        product_id: str, 
        image_url: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Add single product to index.
        
        Args:
            product_id: Unique product identifier from database
            image_url: URL to product image
            metadata: Optional product metadata (for logging only)
        
        Returns:
            Status dict with faiss_id and processing time
        
        Raises:
            ValueError: Invalid input
            RuntimeError: Indexing failed
        """
        global _additions_since_save, _product_mapping
        
        start_time = time.time()
        
        # Validate input
        if not product_id or not product_id.strip():
            raise ValueError("product_id cannot be empty")
        
        if not image_url or not image_url.strip():
            raise ValueError("image_url cannot be empty")
        
        product_id = str(product_id).strip()
        
        # Check if already indexed
        with _index_lock:
            if product_id in _product_mapping:
                existing_idx = _product_mapping[product_id]
                return {
                    "status": "already_indexed",
                    "product_id": product_id,
                    "faiss_id": existing_idx,
                    "message": "Product already in index (use update endpoint to modify)"
                }
        
        try:
            # Download image
            image_bytes = self._download_image(image_url)
            
            # Generate embedding
            embedding = get_embedding(image_bytes)
            
            if embedding is None:
                raise RuntimeError("Failed to generate embedding from image")
            
            # Ensure correct shape (handle both 1D and 2D arrays)
            if embedding.ndim == 1:
                if embedding.shape[0] != EMBEDDING_DIM:
                    raise RuntimeError(f"Invalid embedding dimension: {embedding.shape[0]}, expected {EMBEDDING_DIM}")
                embedding = embedding.reshape(1, -1)
            elif embedding.ndim == 2:
                if embedding.shape[1] != EMBEDDING_DIM:
                    raise RuntimeError(f"Invalid embedding dimension: {embedding.shape[1]}, expected {EMBEDDING_DIM}")
            else:
                raise RuntimeError(f"Invalid embedding shape: {embedding.shape}")
            
            # Add to FAISS index (thread-safe)
            with _index_lock:
                # Ensure model is loaded
                _load_model_once()
                
                # Add embedding to index (already 2D)
                embedding_2d = embedding.astype(np.float32)
                self.index.add(embedding_2d)
                
                # Get new FAISS ID (last position)
                faiss_id = self.index.ntotal - 1
                
                # Update id_map
                self.id_map = np.append(self.id_map, product_id)
                
                # Update mapping
                _product_mapping[product_id] = faiss_id
                
                # Increment counter
                _additions_since_save += 1
                
                # Auto-save if threshold reached
                if _additions_since_save >= AUTO_SAVE_INTERVAL:
                    self._save_index()
            
            processing_time = round((time.time() - start_time) * 1000, 2)
            
            return {
                "status": "indexed",
                "product_id": product_id,
                "faiss_id": faiss_id,
                "embedding_dim": EMBEDDING_DIM,
                "processing_time_ms": processing_time,
                "auto_saved": _additions_since_save == 0
            }
        
        except Exception as e:
            raise RuntimeError(f"Failed to index product {product_id}: {str(e)}")
    
    def bulk_add_products(
        self,
        products: List[Dict[str, Any]],
        batch_size: int = 16
    ) -> Dict[str, Any]:
        """
        Add multiple products efficiently.
        
        Args:
            products: List of dicts with {product_id, image_url, ...}
            batch_size: Number to process in each batch
        
        Returns:
            Summary with success/failure counts
        """
        start_time = time.time()
        results = {
            "total": len(products),
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "errors": []
        }
        
        for i, product in enumerate(products):
            try:
                product_id = str(product.get("product_id", "")).strip()
                image_url = product.get("image_url", "").strip()
                
                if not product_id or not image_url:
                    results["failed"] += 1
                    results["errors"].append({
                        "index": i,
                        "error": "Missing product_id or image_url"
                    })
                    continue
                
                result = self.add_product(product_id, image_url)
                
                if result["status"] == "already_indexed":
                    results["skipped"] += 1
                else:
                    results["successful"] += 1
            
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "index": i,
                    "product_id": product.get("product_id"),
                    "error": str(e)
                })
        
        # Force save after bulk operation
        with _index_lock:
            self._save_index()
        
        processing_time = round((time.time() - start_time) * 1000, 2)
        results["processing_time_ms"] = processing_time
        results["saved_to_disk"] = True
        
        return results
    
    def update_product(
        self,
        product_id: str,
        image_url: str
    ) -> Dict[str, Any]:
        """
        Update existing product embedding.
        
        Strategy: Soft delete old + add new (preserves index structure)
        
        Args:
            product_id: Product to update
            image_url: New image URL
        
        Returns:
            Status dict
        """
        global _deleted_products
        
        product_id = str(product_id).strip()
        
        # Check if exists
        with _index_lock:
            if product_id not in _product_mapping:
                raise ValueError(f"Product {product_id} not found in index")
            
            # Mark old entry as deleted
            old_faiss_id = _product_mapping[product_id]
            self.id_map[old_faiss_id] = "__DELETED__"
            _deleted_products.add(product_id)
            del _product_mapping[product_id]
        
        # Add new embedding
        result = self.add_product(product_id, image_url)
        result["status"] = "updated"
        result["old_faiss_id"] = old_faiss_id
        
        return result
    
    def delete_product(self, product_id: str) -> Dict[str, Any]:
        """
        Soft delete product from index.
        
        Marks entry as deleted without rebuilding index.
        
        Args:
            product_id: Product to delete
        
        Returns:
            Status dict
        """
        global _deleted_products
        
        product_id = str(product_id).strip()
        
        with _index_lock:
            if product_id not in _product_mapping:
                return {
                    "status": "not_found",
                    "product_id": product_id,
                    "message": "Product not in index"
                }
            
            # Soft delete
            faiss_id = _product_mapping[product_id]
            self.id_map[faiss_id] = "__DELETED__"
            _deleted_products.add(product_id)
            del _product_mapping[product_id]
            
            # Save changes
            self._save_index()
        
        return {
            "status": "deleted",
            "product_id": product_id,
            "faiss_id": faiss_id,
            "deleted_at": datetime.now().isoformat()
        }
    
    def rebuild_index(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Full index rebuild from product list.
        
        Use sparingly - only for maintenance or corruption recovery.
        
        Args:
            products: List of all products with {product_id, image_url}
        
        Returns:
            Rebuild status
        """
        global _product_mapping, _deleted_products, _additions_since_save, _index_version
        
        start_time = time.time()
        
        print(f"[PHASE 5] Starting full index rebuild with {len(products)} products")
        
        with _index_lock:
            # Create new index
            new_index = faiss.IndexFlatL2(EMBEDDING_DIM)
            new_id_map = []
            new_mapping = {}
            
            successful = 0
            failed = 0
            
            for product in products:
                try:
                    product_id = str(product.get("product_id", "")).strip()
                    image_url = product.get("image_url", "").strip()
                    
                    if not product_id or not image_url:
                        failed += 1
                        continue
                    
                    # Download and embed
                    image_bytes = self._download_image(image_url)
                    embedding = get_embedding(image_bytes)
                    
                    if embedding is None:
                        failed += 1
                        continue
                    
                    # Add to new index
                    embedding_2d = embedding.reshape(1, -1).astype(np.float32)
                    new_index.add(embedding_2d)
                    new_id_map.append(product_id)
                    new_mapping[product_id] = len(new_id_map) - 1
                    
                    successful += 1
                
                except Exception as e:
                    print(f"[PHASE 5] Failed to index {product.get('product_id')}: {e}")
                    failed += 1
            
            # Replace old index
            self.index = new_index
            self.id_map = np.array(new_id_map, dtype=object)
            _product_mapping = new_mapping
            _deleted_products = set()
            _additions_since_save = 0
            _index_version = int(time.time())
            
            # Save immediately
            self._save_index()
        
        processing_time = round((time.time() - start_time) * 1000, 2)
        
        return {
            "status": "rebuilt",
            "total_products": len(products),
            "successful": successful,
            "failed": failed,
            "active_vectors": self.index.ntotal,
            "processing_time_ms": processing_time,
            "index_version": _index_version
        }
    
    def get_stats(self) -> IndexStats:
        """Get current index statistics."""
        global _additions_since_save, _index_version, _deleted_products
        
        index_size_mb = 0.0
        if os.path.exists(INDEX_PATH):
            index_size_mb = os.path.getsize(INDEX_PATH) / (1024 * 1024)
        
        return IndexStats(
            total_products=self.index.ntotal if self.index else 0,
            active_products=len(_product_mapping),
            deleted_products=len(_deleted_products),
            index_version=_index_version,
            last_save_time=self.last_save_time,
            additions_since_save=_additions_since_save,
            index_size_mb=round(index_size_mb, 2),
            mapping_entries=len(_product_mapping)
        )
    
    def _save_index(self):
        """Save index and id_map to disk (internal use)."""
        global _additions_since_save
        
        if self.index is None or self.id_map is None:
            return
        
        # Ensure artifacts directory exists
        os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(self.index, INDEX_PATH)
        
        # Save ID mapping
        np.save(IDMAP_PATH, self.id_map)
        
        self.last_save_time = datetime.now()
        _additions_since_save = 0
        
        print(f"💾 [PHASE 5] Index saved: {self.index.ntotal} vectors, {len(_product_mapping)} active")
    
    def _download_image(self, url: str, retries: int = MAX_RETRIES) -> bytes:
        """
        Download image from URL with retries.
        
        Args:
            url: Image URL
            retries: Number of retry attempts
        
        Returns:
            Image bytes
        
        Raises:
            RuntimeError: Download failed
        """
        for attempt in range(retries):
            try:
                response = requests.get(url, timeout=REQUEST_TIMEOUT, stream=True)
                response.raise_for_status()
                
                # Validate it's an image
                image_bytes = response.content
                Image.open(BytesIO(image_bytes)).verify()
                
                return image_bytes
            
            except Exception as e:
                if attempt == retries - 1:
                    raise RuntimeError(f"Failed to download image after {retries} attempts: {str(e)}")
                time.sleep(0.5 * (attempt + 1))  # Exponential backoff


# Global singleton instance
_index_manager: Optional[IndexManager] = None


def get_index_manager() -> IndexManager:
    """Get or create global index manager instance."""
    global _index_manager
    
    if _index_manager is None:
        _index_manager = IndexManager()
    
    return _index_manager
