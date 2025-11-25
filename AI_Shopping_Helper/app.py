"""
Main FastAPI application for AI Shopping Helper
Optimized for better CPU and memory management
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routes import router as api_router
from backend.api.hybrid_search_routes import router as hybrid_router
from backend.ai.visual_search.api import router as visual_search_router
from backend.api.admin_index_routes import router as admin_index_router  # PHASE 5
from backend.database.db_connection import init_db
import logging
import os
import gc
import asyncio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# PHASE 1: Background cleanup task handle
_cleanup_task = None

# PHASE 1: Background task for memory cleanup
async def periodic_cleanup():
    """Periodically clean up unused resources"""
    try:
        while True:
            await asyncio.sleep(180)  # Every 3 minutes
            
            try:
                # Check and unload idle models
                from backend.ai.visual_search.yolo_world_detector import _check_and_unload_idle_model
                from backend.ai.visual_search.pipeline import _check_and_unload_idle_model as clip_unload
                
                yolo_unloaded = _check_and_unload_idle_model()
                clip_unloaded = clip_unload()
                
                if yolo_unloaded or clip_unloaded:
                    logger.info("[PHASE 1] Cleaned up idle models to free memory")
                
                # Force garbage collection
                gc.collect()
            except Exception as e:
                logger.error(f"Error during cleanup: {e}")
    except asyncio.CancelledError:
        logger.info("[PHASE 1] Cleanup task cancelled")

def create_app():
    """Create and configure the FastAPI application"""
    app = FastAPI(
        title="AI Shopping Helper",
        description="Smart Product Comparison for India - Memory Optimized",
        version="2.0.0"
    )
    
    # Enable CORS for Next.js frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000", 
            "http://127.0.0.1:3000",
            "http://localhost:3002",  # Frontend dev server
            "http://127.0.0.1:3002"
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # OPTIMIZATION: Add middleware to clean up after each request
    @app.middleware("http")
    async def cleanup_middleware(request: Request, call_next):
        response = await call_next(request)
        
        # Clean up after heavy operations (visual search, hybrid search)
        if any(path in request.url.path for path in ['/api/visual/', '/api/hybrid/']):
            gc.collect()
        
        return response
    
    # Include API routes
    app.include_router(api_router, prefix="/api")
    app.include_router(hybrid_router, prefix="/api/hybrid")
    app.include_router(visual_search_router, prefix="/api/visual", tags=["Visual Search"])
    # Compatibility: also mount the same router under /api/v1 to match external contract
    app.include_router(visual_search_router, prefix="/api/v1", tags=["Visual Search v1"])
    # PHASE 5: Admin indexing routes (database-agnostic)
    app.include_router(admin_index_router, tags=["Admin Indexing"])
    
    # Initialize database
    init_db()
    
    # PHASE 1: Start background cleanup task
    @app.on_event("startup")
    async def startup_event():
        global _cleanup_task
        _cleanup_task = asyncio.create_task(periodic_cleanup())
        logger.info("[PHASE 1] Started periodic memory cleanup task")
        
        # Pre-warm detection models in background
        logger.info("[PHASE 6] Pre-warming GroundingDINO + SAM2 models...")
        asyncio.create_task(prewarm_models())
    
    async def prewarm_models():
        """Pre-load detection models to reduce first detection delay"""
        try:
            from backend.ai.visual_search.grounding_dino_sam2_detector import get_detector
            detector = get_detector()
            detector._ensure_model_loaded()
            logger.info("[PHASE 6] ✓ Models pre-warmed successfully!")
        except Exception as e:
            logger.warning(f"[PHASE 6] Model pre-warming failed: {e}")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        global _cleanup_task
        if _cleanup_task:
            _cleanup_task.cancel()
            try:
                await _cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("[PHASE 1] Stopped cleanup task")
    
    @app.get("/")
    async def root():
        """Root endpoint - API information"""
        return {
            "message": "AI Shopping Helper API",
            "version": "2.0.0",
            "frontend": "Next.js + React + TypeScript",
            "backend": "FastAPI + SQLite",
            "optimizations": "Memory-optimized with auto-cleanup",
            "docs": "/docs",
            "health": "/health"
        }
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint with memory info"""
        import psutil
        process = psutil.Process()
        memory_info = process.memory_info()
        
        return {
            "status": "healthy",
            "service": "AI Shopping Helper",
            "memory_usage_mb": round(memory_info.rss / 1024 / 1024, 2),
            "cpu_percent": process.cpu_percent(interval=0.1)
        }
    
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    
    # OPTIMIZATION: Configure uvicorn for better performance and lower CPU usage
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=5000,
        reload=False,  # Disable auto-reload in production to save CPU
        workers=1,  # Single worker to reduce memory footprint
        timeout_keep_alive=30,  # Close idle connections faster
        limit_concurrency=10,  # Limit concurrent requests to prevent CPU spikes
        limit_max_requests=1000  # Restart worker after 1000 requests to prevent memory leaks
    )
