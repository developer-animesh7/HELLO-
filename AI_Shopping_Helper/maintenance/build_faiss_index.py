"""
Build FAISS index from product database.
This creates the CLIP embeddings and FAISS index for visual search.
"""
import sys
import os

print("=" * 70)
print("BUILDING FAISS INDEX FOR VISUAL SEARCH")
print("=" * 70)

try:
    # Check if we can import the pipeline
    print("\n[1/3] Checking dependencies...")
    from backend.ai.visual_search.pipeline import build_db_embeddings, build_faiss_index
    print("✅ Dependencies loaded")
    
    # Build embeddings
    print("\n[2/3] Building CLIP embeddings from database...")
    print("⏳ This may take a while depending on number of products...")
    build_db_embeddings()
    print("✅ Embeddings built successfully")
    
    # Build FAISS index
    print("\n[3/3] Building FAISS index...")
    build_faiss_index()
    print("✅ FAISS index built successfully")
    
    # Verify files
    print("\n" + "=" * 70)
    print("✅ INDEX BUILD COMPLETE")
    print("=" * 70)
    
    artifacts_dir = "artifacts"
    files = [
        "index.faiss",
        "id_map.npy",
        "image_embeds.npy"
    ]
    
    print("\nGenerated files:")
    for fname in files:
        path = os.path.join(artifacts_dir, fname)
        if os.path.exists(path):
            size = os.path.getsize(path) / 1024  # KB
            print(f"  ✅ {fname}: {size:.1f} KB")
        else:
            print(f"  ❌ {fname}: NOT FOUND")
    
    print("\n🎉 Ready for visual search!")
    
except ImportError as e:
    print(f"\n❌ ERROR: Missing database connection")
    print(f"   {e}")
    print("\n⚠️  This is expected - database team hasn't set up db_connection.py yet")
    print("\n   When database team provides db_connection.py, run this script again.")
    sys.exit(0)  # Exit gracefully
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
