"""Smoke test for visual search pipeline.

Steps:
1. Hit /api/visual/index-stats to confirm index ready.
2. Download a sample image (person/product scene) for detection.
3. Call /api/visual/detect-objects; take first bbox (if any).
4. For a set of category hints, call /api/visual/visual-search with bbox + category.
5. Summarize counts & timing; exit non-zero if any category returns 0 results.

Usage:
  python maintenance/smoke_test_visual_search.py --backend http://localhost:5000 --categories Smartphone,Laptop,Watch,Shirt

"""
from __future__ import annotations
import argparse
import sys
import time
import tempfile
import os
import json
from typing import List

import requests

DEFAULT_TEST_IMAGE = "https://picsum.photos/id/1025/640/640.jpg"  # deterministic person/outdoor


def fetch_image(url: str) -> bytes:
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    return r.content


def detect_objects(backend: str, img_bytes: bytes):
    files = {"file": ("test.jpg", img_bytes, "image/jpeg")}
    r = requests.post(f"{backend}/api/visual/detect-objects", files=files, timeout=60)
    r.raise_for_status()
    return r.json()


def visual_search(backend: str, img_bytes: bytes, bbox: str | None, category: str | None):
    params = {}
    if bbox:
        params["bbox"] = bbox
    if category:
        params["category"] = category
    files = {"file": ("test.jpg", img_bytes, "image/jpeg")}
    r = requests.post(f"{backend}/api/visual/visual-search", params=params, files=files, timeout=120)
    r.raise_for_status()
    return r.json()


def main():
    parser = argparse.ArgumentParser(description="Smoke test visual search")
    parser.add_argument("--backend", default="http://localhost:5000", help="Backend base URL")
    parser.add_argument("--image", default=DEFAULT_TEST_IMAGE, help="Test image URL")
    parser.add_argument("--categories", default="Smartphone,Laptop,Watch,Shirt", help="Comma list of categories to test")
    parser.add_argument("--no-fail", action="store_true", help="Do not exit non-zero if a category has zero results")
    args = parser.parse_args()

    backend = args.backend.rstrip("/")

    print("=== Smoke Test: Visual Search ===")
    print(f"Backend: {backend}")

    # 1. Index stats
    try:
        stats = requests.get(f"{backend}/api/visual/index-stats", timeout=30).json()
        if stats.get("status") != "ready":
            print("ERROR: Index not ready", stats)
            sys.exit(2)
        print(f"Index: {stats.get('vector_count')} vectors | dim={stats.get('embedding_dimension')} | model={stats.get('model')}")
    except Exception as e:
        print(f"Failed to fetch index stats: {e}")
        sys.exit(2)

    # 2. Fetch test image
    try:
        img_bytes = fetch_image(args.image)
        print(f"Fetched test image: {len(img_bytes)/1024:.1f} KB")
    except Exception as e:
        print(f"Failed to fetch test image: {e}")
        sys.exit(2)

    # 3. Detect objects
    try:
        det_start = time.time()
        det = detect_objects(backend, img_bytes)
        det_ms = (time.time() - det_start) * 1000
        print(f"Detection: {det.get('total_objects')} objects in {det_ms:.1f}ms")
        bbox = None
        if det.get("objects"):
            o = det["objects"][0]
            # Our detector returns bbox list [x1,y1,x2,y2]
            if isinstance(o.get("bbox"), list) and len(o["bbox"]) == 4:
                x1, y1, x2, y2 = o["bbox"]
                bbox = f"{x1},{y1},{x2},{y2}"
                print(f"Using bbox: {bbox} (class={o.get('class')}, conf={o.get('confidence'):.2f})")
            else:
                print("BBox format unexpected; proceeding without crop")
        else:
            print("No objects detected; proceeding without bbox")
    except Exception as e:
        print(f"Object detection failed: {e}")
        sys.exit(2)

    categories = [c.strip() for c in args.categories.split(',') if c.strip()]
    results_summary = []
    failures = 0

    # 4. Visual search per category
    for cat in categories:
        try:
            start = time.time()
            res = visual_search(backend, img_bytes, bbox, cat)
            ms = (time.time() - start) * 1000
            count = res.get("total_results")
            print(f"Category '{cat}': {count} results in {ms:.1f}ms (embed={res.get('performance',{}).get('embedding_ms')}ms search={res.get('performance',{}).get('search_ms')}ms)")
            results_summary.append({"category": cat, "count": count, "time_ms": round(ms,1)})
            if count == 0:
                failures += 1
        except Exception as e:
            print(f"Category '{cat}' search failed: {e}")
            results_summary.append({"category": cat, "count": -1, "error": str(e)})
            failures += 1

    # 5. Summary table
    print("\nSummary:")
    print("Category        Count   Time(ms)")
    print("--------------------------------")
    for row in results_summary:
        cat = row["category"]
        cnt = row.get("count")
        t = row.get("time_ms", "-")
        print(f"{cat:12}  {cnt:5}   {t:7}")

    # JSON output file
    out_path = os.path.join(tempfile.gettempdir(), "visual_search_smoke_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"backend": backend, "results": results_summary}, f, indent=2)
    print(f"\nWrote JSON results: {out_path}")

    if failures and not args.no_fail:
        print(f"Smoke test FAILED: {failures} category(s) returned zero or error")
        sys.exit(1)

    print("Smoke test PASSED")


if __name__ == "__main__":
    main()
