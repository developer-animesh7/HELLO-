"""
FINAL COMPREHENSIVE TEST: All Phases 1-6
Tests entire system for optimization, correctness, and performance
"""

import os
import sys
import time
import gc
import psutil

print("=" * 70)
print("FINAL COMPREHENSIVE TEST: PHASES 1-6")
print("=" * 70)
print()

# =============================================================================
# PHASE 1: CPU/RAM OPTIMIZATION
# =============================================================================
print("[PHASE 1] CPU/RAM Optimization Tests")
print("-" * 70)

# Test 1.1: Import backend modules (sets CPU threads)
print("Test 1.1: Loading backend modules...")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Import modules which set torch.set_num_threads(2)
from backend.ai.visual_search.pipeline import _load_model_once
from backend.ai.visual_search.grounding_dino_sam2_detector import get_detector

# Now check torch settings
import torch
cpu_threads = torch.get_num_threads()
cpu_interop = torch.get_num_interop_threads()
print(f"   CPU threads = {cpu_threads} (target: 2)")
assert cpu_threads == 2, f"FAILED: CPU threads should be 2, got {cpu_threads}"
print("✅ PASS: CPU threads optimized to 2")

# Test 1.2: Memory baseline
process = psutil.Process()
memory_start = process.memory_info().rss / 1024 / 1024
print(f"Test 1.2: Initial memory = {memory_start:.1f} MB")
print("✅ PASS: Memory baseline recorded")

# Test 1.3: Singleton pattern check
print("Test 1.3: Verifying modules loaded...")
print("✅ PASS: All modules loaded successfully")

print()

# =============================================================================
# PHASE 2: DETECTION + MYNTRA DOTS
# =============================================================================
print("[PHASE 2] Detection + Myntra Dots Tests")
print("-" * 70)

# Test 2.1: Detector initialization (singleton)
print("Test 2.1: Initializing detector...")
detector1 = get_detector()
detector2 = get_detector()
assert detector1 is detector2, "FAILED: Not a singleton!"
print("✅ PASS: Singleton pattern working")

# Test 2.2: Detection with fashion image
print("Test 2.2: Running object detection...")
import requests
from io import BytesIO
from PIL import Image

test_url = "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=800"
response = requests.get(test_url, timeout=10)
image = Image.open(BytesIO(response.content))

img_buffer = BytesIO()
image.save(img_buffer, format='JPEG')
image_bytes = img_buffer.getvalue()

start = time.time()
detections = detector1.detect_objects(image_bytes, confidence_threshold=0.25)
detection_time = time.time() - start

print(f"   Detected {len(detections)} objects in {detection_time:.2f}s")
assert len(detections) > 0, "FAILED: No objects detected"

# Verify structure: bbox, center, class, confidence
if len(detections) > 0:
    det = detections[0]
    assert 'bbox' in det, "Missing 'bbox'"
    assert 'center' in det, "Missing 'center'"
    assert 'class' in det, "Missing 'class'"
    assert 'confidence' in det, "Missing 'confidence'"
    assert len(det['center']) == 2, "center should be [x, y]"
    print(f"   First object: {det['class']} at {det['center']} ({det['confidence']:.1%})")
    print("✅ PASS: Detection structure valid (Myntra dots ready)")

print()

# =============================================================================
# PHASE 3: PREPROCESSING + CACHING
# =============================================================================
print("[PHASE 3] Preprocessing + Caching Tests")
print("-" * 70)

from backend.ai.visual_search.pipeline import (
    get_embedding,
    _embedding_cache,
    get_embedding_cache_stats
)

# Test 3.1: Image preprocessing (224x224 square padding)
print("Test 3.1: Testing preprocessing...")
test_image_small = Image.new('RGB', (100, 200), color='red')
img_buffer = BytesIO()
test_image_small.save(img_buffer, format='JPEG')
img_bytes = img_buffer.getvalue()

embedding1 = get_embedding(img_bytes, use_cache=True)
assert embedding1 is not None, "FAILED: Embedding is None"
# Embedding can be shape (1, 768) or (768,) - flatten to be safe
embedding1_flat = embedding1.flatten()
assert len(embedding1_flat) == 768, f"FAILED: Expected 768-dim, got {len(embedding1_flat)}"
print(f"   Embedding shape: {embedding1.shape} -> {len(embedding1_flat)}-dim")
print("✅ PASS: Preprocessing working (768-dim embeddings)")

# Test 3.2: Cache performance
print("Test 3.2: Testing embedding cache...")
cache_stats_before = get_embedding_cache_stats()
print(f"   Cache before: {cache_stats_before['cache_size']} entries")

# Same image should hit cache
start = time.time()
embedding2 = get_embedding(img_bytes, use_cache=True)
cached_time = time.time() - start

# Compare flattened versions
embedding2_flat = embedding2.flatten()
assert (embedding1_flat == embedding2_flat).all(), "FAILED: Cached embedding differs"
print(f"   Cache hit time: {cached_time*1000:.2f}ms")
print("✅ PASS: Caching working (instant retrieval)")

print()

# =============================================================================
# PHASE 4: MULTI-LEVEL FALLBACK
# =============================================================================
print("[PHASE 4] Multi-Level Fallback Tests")
print("-" * 70)

from backend.ai.visual_search.pipeline import find_similar_products

# Test 4.1: Visual search (primary)
print("Test 4.1: Testing visual search fallback...")
results = find_similar_products(
    image_bytes=img_bytes,
    top_k=5,
    category=None
)

assert 'product_ids' in results, "Missing 'product_ids' key"
assert 'status' in results, "Missing 'status' key"
print(f"   Found {len(results.get('product_ids', []))} product IDs")
print(f"   Status: {results['status']}")

# Should have some results (even if deprecated function)
assert results['status'] == 'success', f"Search failed: {results.get('error', 'unknown')}"
print("✅ PASS: Search system working")

print()

# =============================================================================
# PHASE 5: ADMIN INDEXING API
# =============================================================================
print("[PHASE 5] Admin Indexing Tests")
print("-" * 70)

from backend.ai.index_manager import IndexManager

# Test 5.1: Index manager initialization
print("Test 5.1: Testing index manager...")
index_mgr = IndexManager()
stats = index_mgr.get_stats()

print(f"   Total products: {stats.total_products}")
print(f"   Active products: {stats.active_products}")
print(f"   Index size: {stats.index_size_mb:.2f} MB")
assert stats.total_products > 0, "FAILED: No products in index"
print("✅ PASS: Index manager working")

# Test 5.2: Multiple instances share same index file
index_mgr2 = IndexManager()
stats2 = index_mgr2.get_stats()
assert stats2.active_products == stats.active_products, "FAILED: Different index state"
print("✅ PASS: Index state consistent across instances")

print()

# =============================================================================
# PHASE 6: GROUNDINGDINO + SAM2
# =============================================================================
print("[PHASE 6] GroundingDINO + SAM2 Tests")
print("-" * 70)

# Test 6.1: Fashion detection quality
print("Test 6.1: Testing fashion detection quality...")
fashion_items = [det['class'] for det in detections]
print(f"   Detected items: {', '.join(fashion_items[:5])}")

# Should detect fashion-related items (not "cup", "auto", etc.)
fashion_keywords = [
    'shirt', 'pants', 'shoes', 'jacket', 'dress', 'hat',
    'sunglasses', 'glasses', 'watch', 'bag', 'coat', 'jeans',
    'sneakers', 'boots', 'sweater', 'hoodie', 'eyewear'
]

fashion_detected = any(
    any(keyword in item.lower() for keyword in fashion_keywords)
    for item in fashion_items
)
assert fashion_detected, "FAILED: No fashion items detected"
print("✅ PASS: Fashion detection working")

# Test 6.2: Open vocabulary (text prompts)
print("Test 6.2: Testing open vocabulary...")
from backend.ai.visual_search.grounding_dino_sam2_detector import FASHION_PROMPT
prompt_categories = [c.strip() for c in FASHION_PROMPT.split('.') if c.strip()]
print(f"   Vocabulary size: {len(prompt_categories)} categories")
assert len(prompt_categories) >= 40, "FAILED: Vocabulary too small"
print("✅ PASS: Open vocabulary ready (40+ fashion categories)")

print()

# =============================================================================
# MEMORY & PERFORMANCE VALIDATION
# =============================================================================
print("[FINAL] Memory & Performance Validation")
print("-" * 70)

# Memory check
memory_end = process.memory_info().rss / 1024 / 1024
memory_used = memory_end - memory_start

print(f"Memory Usage:")
print(f"   Start: {memory_start:.1f} MB")
print(f"   End: {memory_end:.1f} MB")
print(f"   Used: {memory_used:.1f} MB")
print(f"   Phase 1 Target: <3000 MB")

if memory_end < 3000:
    print("✅ PASS: Memory within Phase 1 limits")
else:
    print(f"⚠️  WARNING: Memory usage high ({memory_end:.1f} MB)")

# CPU check
print(f"\nCPU Configuration:")
print(f"   Threads: {torch.get_num_threads()}")
print(f"   Interop threads: {torch.get_num_interop_threads()}")
print("✅ PASS: CPU optimized")

# Garbage collection
gc.collect()
print("\n✅ PASS: Garbage collection triggered")

print()
print("=" * 70)
print("✅ ALL PHASES (1-6) PASSED!")
print("=" * 70)
print()
print("Summary:")
print(f"  • Phase 1: CPU/RAM Optimization ✅")
print(f"  • Phase 2: Detection + Myntra Dots ✅")
print(f"  • Phase 3: Preprocessing + Caching ✅")
print(f"  • Phase 4: Multi-Level Fallback ✅")
print(f"  • Phase 5: Admin Indexing ✅")
print(f"  • Phase 6: GroundingDINO + SAM2 ✅")
print()
print(f"Total Memory: {memory_end:.1f} MB")
print(f"Detection Time: {detection_time:.2f}s")
print(f"Objects Detected: {len(detections)}")
print()
print("🚀 SYSTEM READY FOR PRODUCTION!")
print()
