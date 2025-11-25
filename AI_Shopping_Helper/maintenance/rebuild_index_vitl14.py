"""
Rebuild FAISS index with OpenCLIP ViT-L/14 (768-dim embeddings) and IndexFlatL2.

Run this script after upgrading from ViT-B/32 to ViT-L/14.
It will regenerate all embeddings and rebuild the FAISS index.

Usage:
    python maintenance/rebuild_index_vitl14.py

Requirements:
    - products.json with image URLs
    - Internet connection (for downloading images)
    - ~2-5 minutes for 20-50 products on i5 CPU
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.ai.visual_search.pipeline import (
    build_json_embeddings,
    build_faiss_index,
    reset_index_cache,
    MODEL_NAME,
    EMBEDDING_DIM
)
import time

def main():
    print("="*60)
    print("FAISS Index Rebuild for OpenCLIP ViT-L/14")
    print("="*60)
    print(f"Model: {MODEL_NAME}")
    print(f"Embedding Dimension: {EMBEDDING_DIM}")
    print(f"Index Type: IndexFlatL2 (Euclidean distance)")
    print("="*60)
    
    # Step 1: Build embeddings from JSON
    print("\n[1/3] Building embeddings from products.json...")
    start_time = time.time()
    
    try:
        build_json_embeddings()
        embed_time = time.time() - start_time
        print(f"✅ Embeddings built in {embed_time:.1f}s")
    except Exception as e:
        print(f"❌ Failed to build embeddings: {e}")
        return 1
    
    # Step 2: Build FAISS index
    print("\n[2/3] Building FAISS IndexFlatL2...")
    start_time = time.time()
    
    try:
        build_faiss_index()
        index_time = time.time() - start_time
        print(f"✅ Index built in {index_time:.1f}s")
    except Exception as e:
        print(f"❌ Failed to build index: {e}")
        return 1
    
    # Step 3: Reset in-memory cache
    print("\n[3/3] Resetting in-memory cache...")
    try:
        reset_index_cache()
        print("✅ Cache reset")
    except Exception as e:
        print(f"⚠️  Cache reset failed: {e}")
    
    print("\n" + "="*60)
    print("🎉 Index rebuild complete!")
    print(f"Total time: {embed_time + index_time:.1f}s")
    print("="*60)
    print("\nNext steps:")
    print("1. Restart backend: python -m uvicorn app:app --port 5000")
    print("2. Test detection: curl -F file=@image.jpg http://localhost:5000/api/visual/detect-objects")
    print("3. Test search: curl -F file=@image.jpg http://localhost:5000/api/visual/visual-search")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
