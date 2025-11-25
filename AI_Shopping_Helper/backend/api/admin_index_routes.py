"""
PHASE 5: Admin Indexing API Routes
Database-agnostic endpoints for managing FAISS index.

These endpoints ONLY handle indexing operations.
Database CRUD is handled by the backend/database team.
"""
from fastapi import APIRouter, HTTPException, Body, Query
from fastapi.responses import JSONResponse
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, validator
import logging

from ..ai.index_manager import get_index_manager

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/admin/index", tags=["Admin Indexing"])


# ============================================================================
# Request Models
# ============================================================================

class ProductIndexRequest(BaseModel):
    """Single product indexing request."""
    product_id: str = Field(..., description="Unique product ID from database")
    image_url: str = Field(..., description="URL to product image")
    category: Optional[str] = Field(None, description="Product category (optional)")
    name: Optional[str] = Field(None, description="Product name (optional)")
    
    @validator('product_id')
    def validate_product_id(cls, v):
        if not v or not v.strip():
            raise ValueError("product_id cannot be empty")
        return v.strip()
    
    @validator('image_url')
    def validate_image_url(cls, v):
        if not v or not v.strip():
            raise ValueError("image_url cannot be empty")
        v = v.strip()
        if not v.startswith(('http://', 'https://')):
            raise ValueError("image_url must be a valid HTTP(S) URL")
        return v


class BulkIndexRequest(BaseModel):
    """Bulk product indexing request."""
    products: List[Dict[str, Any]] = Field(
        ..., 
        description="List of products with product_id and image_url",
        min_items=1,
        max_items=1000
    )
    batch_size: int = Field(default=16, ge=1, le=100, description="Batch processing size")


class RebuildIndexRequest(BaseModel):
    """Full index rebuild request."""
    products: List[Dict[str, Any]] = Field(
        ..., 
        description="Complete list of products to rebuild index",
        min_items=1
    )
    confirm: bool = Field(
        default=False, 
        description="Must be true to confirm destructive rebuild"
    )
    
    @validator('confirm')
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("confirm must be true to proceed with rebuild")
        return v


# ============================================================================
# Endpoints
# ============================================================================

@router.post("/add")
async def add_product(request: ProductIndexRequest):
    """
    PHASE 5: Add single product to FAISS index.
    
    Database-agnostic: Works with any backend storage.
    
    Flow:
    1. DB team adds product to database
    2. DB team calls this endpoint with product_id + image_url
    3. This endpoint downloads image, generates embedding, adds to FAISS
    4. Returns indexing status
    
    **Does NOT modify database - only updates FAISS index.**
    
    Args:
        request: Product data with product_id and image_url
    
    Returns:
        Indexing status with FAISS vector ID
    
    Example:
        ```json
        {
            "product_id": "nike-air-123",
            "image_url": "https://example.com/nike-shoes.jpg",
            "category": "shoes",
            "name": "Nike Air Max"
        }
        ```
    
    Response:
        ```json
        {
            "status": "indexed",
            "product_id": "nike-air-123",
            "faiss_id": 1234,
            "embedding_dim": 768,
            "processing_time_ms": 85.3,
            "auto_saved": true
        }
        ```
    """
    try:
        manager = get_index_manager()
        
        result = manager.add_product(
            product_id=request.product_id,
            image_url=request.image_url,
            metadata={
                "category": request.category,
                "name": request.name
            }
        )
        
        logger.info(f"[PHASE 5] Indexed product {request.product_id} → FAISS ID {result.get('faiss_id')}")
        
        return JSONResponse(content=result, status_code=201)
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"[PHASE 5] Indexing error: {e}")
        raise HTTPException(status_code=500, detail=f"Indexing failed: {str(e)}")


@router.post("/bulk-add")
async def bulk_add_products(request: BulkIndexRequest):
    """
    PHASE 5: Add multiple products to index efficiently.
    
    Use for initial indexing or batch updates.
    
    Args:
        request: List of products to index
    
    Returns:
        Summary with success/failure counts
    
    Example:
        ```json
        {
            "products": [
                {"product_id": "prod1", "image_url": "https://..."},
                {"product_id": "prod2", "image_url": "https://..."}
            ],
            "batch_size": 16
        }
        ```
    
    Response:
        ```json
        {
            "total": 100,
            "successful": 95,
            "failed": 3,
            "skipped": 2,
            "processing_time_ms": 12500.5,
            "saved_to_disk": true,
            "errors": [...]
        }
        ```
    """
    try:
        manager = get_index_manager()
        
        result = manager.bulk_add_products(
            products=request.products,
            batch_size=request.batch_size
        )
        
        logger.info(
            f"[PHASE 5] Bulk indexed {result['successful']}/{result['total']} products "
            f"({result['failed']} failed, {result['skipped']} skipped)"
        )
        
        status_code = 201 if result['failed'] == 0 else 207  # 207 = Multi-Status
        
        return JSONResponse(content=result, status_code=status_code)
    
    except Exception as e:
        logger.error(f"[PHASE 5] Bulk indexing error: {e}")
        raise HTTPException(status_code=500, detail=f"Bulk indexing failed: {str(e)}")


@router.put("/update/{product_id}")
async def update_product(
    product_id: str,
    image_url: str = Body(..., embed=True, description="New image URL")
):
    """
    PHASE 5: Update existing product embedding.
    
    Replaces old embedding with new one (soft delete old + add new).
    
    **Does NOT update database - only refreshes FAISS embedding.**
    
    Args:
        product_id: Product to update
        image_url: New image URL
    
    Returns:
        Update status
    
    Example:
        ```
        PUT /admin/index/update/nike-air-123
        {
            "image_url": "https://example.com/new-image.jpg"
        }
        ```
    
    Response:
        ```json
        {
            "status": "updated",
            "product_id": "nike-air-123",
            "faiss_id": 5678,
            "old_faiss_id": 1234,
            "processing_time_ms": 92.1
        }
        ```
    """
    try:
        manager = get_index_manager()
        
        result = manager.update_product(
            product_id=product_id,
            image_url=image_url
        )
        
        logger.info(f"[PHASE 5] Updated product {product_id}")
        
        return JSONResponse(content=result)
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"[PHASE 5] Update error: {e}")
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")


@router.delete("/delete/{product_id}")
async def delete_product(product_id: str):
    """
    PHASE 5: Remove product from index (soft delete).
    
    Marks product as deleted without rebuilding entire index.
    
    **Does NOT delete from database - only removes from FAISS index.**
    
    Args:
        product_id: Product to remove
    
    Returns:
        Deletion status
    
    Example:
        ```
        DELETE /admin/index/delete/nike-air-123
        ```
    
    Response:
        ```json
        {
            "status": "deleted",
            "product_id": "nike-air-123",
            "faiss_id": 1234,
            "deleted_at": "2025-11-20T10:30:00"
        }
        ```
    """
    try:
        manager = get_index_manager()
        
        result = manager.delete_product(product_id)
        
        if result["status"] == "not_found":
            raise HTTPException(status_code=404, detail=result["message"])
        
        logger.info(f"[PHASE 5] Deleted product {product_id} from index")
        
        return JSONResponse(content=result)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[PHASE 5] Delete error: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


@router.post("/rebuild")
async def rebuild_index(request: RebuildIndexRequest):
    """
    PHASE 5: Full index rebuild (maintenance operation).
    
    ⚠️ **DESTRUCTIVE OPERATION** - Replaces entire index.
    
    Use only for:
    - Initial indexing of all products
    - Recovery from index corruption
    - Major cleanup of deleted products
    
    Args:
        request: Complete product list + confirmation flag
    
    Returns:
        Rebuild summary
    
    Example:
        ```json
        {
            "products": [
                {"product_id": "1", "image_url": "https://..."},
                ...
            ],
            "confirm": true
        }
        ```
    
    Response:
        ```json
        {
            "status": "rebuilt",
            "total_products": 1000,
            "successful": 985,
            "failed": 15,
            "active_vectors": 985,
            "processing_time_ms": 125000.5,
            "index_version": 1700500000
        }
        ```
    """
    try:
        manager = get_index_manager()
        
        logger.warning(f"[PHASE 5] Starting full index rebuild with {len(request.products)} products")
        
        result = manager.rebuild_index(products=request.products)
        
        logger.info(
            f"[PHASE 5] Index rebuilt: {result['successful']}/{result['total_products']} "
            f"products indexed successfully"
        )
        
        return JSONResponse(content=result)
    
    except Exception as e:
        logger.error(f"[PHASE 5] Rebuild error: {e}")
        raise HTTPException(status_code=500, detail=f"Rebuild failed: {str(e)}")


@router.get("/stats")
async def get_index_stats():
    """
    PHASE 5: Get index health metrics.
    
    Returns current state of FAISS index and mapping.
    
    Returns:
        Index statistics
    
    Response:
        ```json
        {
            "total_products": 1000,
            "active_products": 985,
            "deleted_products": 15,
            "index_version": 1700500000,
            "last_save_time": "2025-11-20T10:30:00",
            "additions_since_save": 0,
            "index_size_mb": 12.5,
            "mapping_entries": 985
        }
        ```
    """
    try:
        manager = get_index_manager()
        stats = manager.get_stats()
        
        return JSONResponse(content={
            "total_products": stats.total_products,
            "active_products": stats.active_products,
            "deleted_products": stats.deleted_products,
            "index_version": stats.index_version,
            "last_save_time": stats.last_save_time.isoformat() if stats.last_save_time else None,
            "additions_since_save": stats.additions_since_save,
            "index_size_mb": stats.index_size_mb,
            "mapping_entries": stats.mapping_entries
        })
    
    except Exception as e:
        logger.error(f"[PHASE 5] Stats error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@router.get("/health")
async def index_health_check():
    """
    Quick health check for indexing system.
    
    Returns:
        Health status
    """
    try:
        manager = get_index_manager()
        stats = manager.get_stats()
        
        is_healthy = (
            stats.total_products > 0 and
            stats.active_products > 0 and
            stats.index_size_mb > 0
        )
        
        return JSONResponse(content={
            "status": "healthy" if is_healthy else "empty",
            "active_products": stats.active_products,
            "ready": is_healthy
        })
    
    except Exception as e:
        return JSONResponse(
            content={
                "status": "error",
                "error": str(e),
                "ready": False
            },
            status_code=503
        )
