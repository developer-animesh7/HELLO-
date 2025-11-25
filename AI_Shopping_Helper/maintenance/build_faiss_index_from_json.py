"""Build FAISS index directly from JSON catalog (no database required).

Usage (PowerShell):

  & "venv/Scripts/Activate.ps1"
  python build_faiss_index_from_json.py --catalog data/products.json

Artifacts written to ./artifacts:
  - image_embeds.npy
  - id_map.npy
  - index.faiss

Environment overrides:
  CLIP_MODEL_NAME   (default ViT-B-32 for lower memory, set ViT-L-14 for accuracy)
  CLIP_PRETRAINED   (default openai)
  CLIP_BUILD_BATCH  (default 16)
"""
from __future__ import annotations
import argparse
import os
import sys
import traceback

from backend.ai.visual_search.pipeline import build_json_embeddings, build_faiss_index, reset_index_cache


def main():
    parser = argparse.ArgumentParser(description="Build FAISS index from JSON product catalog")
    parser.add_argument("--catalog", default=os.path.join("data", "products.json"), help="Path to products JSON file")
    parser.add_argument("--skip-embeds", action="store_true", help="Skip embedding rebuild and only rebuild FAISS index")
    args = parser.parse_args()

    print("=" * 70)
    print("BUILDING FAISS INDEX (JSON Catalog Mode)")
    print("=" * 70)
    print(f"Catalog: {args.catalog}")
    print(f"Model : {os.getenv('CLIP_MODEL_NAME', 'ViT-B-32')} / {os.getenv('CLIP_PRETRAINED', 'openai')}\n")

    try:
        if not args.skip_embeds:
            print("[1/3] Generating embeddings from JSON catalog...")
            build_json_embeddings(args.catalog)
            print("✅ Embeddings generated")
        else:
            print("[1/3] Skipped embedding generation (using existing artifacts)")

        print("[2/3] Building FAISS index...")
        build_faiss_index()
        print("✅ FAISS index built")

        print("[3/3] Resetting in-process index cache (if server running)...")
        reset_index_cache()
        print("✅ Cache reset")

        artifacts = [
            "image_embeds.npy",
            "id_map.npy",
            "index.faiss",
        ]
        print("\nArtifacts summary:")
        for f in artifacts:
            p = os.path.join("artifacts", f)
            if os.path.exists(p):
                size_kb = os.path.getsize(p) / 1024
                print(f"  ✅ {f:16} {size_kb:8.1f} KB")
            else:
                print(f"  ❌ {f:16} MISSING")

        print("\n🎉 JSON-based visual search index ready.")
        print("Run a test crop via /api/visual/visual-search to verify results.")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
