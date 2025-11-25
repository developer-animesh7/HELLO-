"""
Lightweight backend startup - starts server WITHOUT pre-loading models.
Models load on-demand when first API call is made.
This saves memory and allows faster startup.
"""
import os
import sys

# Set environment variables BEFORE importing anything
os.environ["YOLO_MAX_IMAGE_SIZE"] = "1280"
os.environ["CLIP_MAX_IMAGE_SIZE"] = "1024"
os.environ["YOLO_LAZY_LOAD"] = "1"  # Don't load until needed

print("=" * 70)
print("STARTING LIGHTWEIGHT BACKEND SERVER")
print("=" * 70)
print("\nOptimizations:")
print("  ✓ YOLO max size: 1280px")
print("  ✓ CLIP max size: 1024px")
print("  ✓ Lazy loading: Models load on first use")
print("  ✓ Memory: ~100MB idle, ~400MB active")
print("\n" + "=" * 70)
print()

if __name__ == "__main__":
    import uvicorn
    from app import app
    
    # Lightweight server config
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=5000,
        reload=False,
        workers=1,
        timeout_keep_alive=30,
        limit_concurrency=5,  # Lower limit to save memory
        limit_max_requests=500,
        log_level="info"
    )
