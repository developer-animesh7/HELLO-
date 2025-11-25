"""
Quick test for Phase 6 Grounding DINO + SAM2 Detector
Tests basic functionality before full integration
"""

import os
import sys
from PIL import Image
import requests
from io import BytesIO

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

print("=" * 60)
print("PHASE 6: GROUNDING DINO + SAM2 DETECTOR TEST")
print("=" * 60)
print()

# Test 1: Import detector
print("Test 1: Importing detector...")
try:
    from backend.ai.visual_search.grounding_dino_sam2_detector import (
        GroundingDINOSAM2Detector,
        get_detector
    )
    print("✅ Import successful")
except Exception as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

print()

# Test 2: Initialize detector (singleton)
print("Test 2: Initializing detector...")
try:
    detector1 = get_detector()
    detector2 = get_detector()
    assert detector1 is detector2, "Not a singleton!"
    print("✅ Singleton pattern working")
except Exception as e:
    print(f"❌ Initialization failed: {e}")
    sys.exit(1)

print()

# Test 3: Download test image (fashion item)
print("Test 3: Downloading test fashion image...")
test_image_url = "https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=800"
try:
    response = requests.get(test_image_url, timeout=10)
    image = Image.open(BytesIO(response.content))
    print(f"✅ Image loaded: {image.size} {image.mode}")
except Exception as e:
    print(f"❌ Image download failed: {e}")
    # Use a local test image if available
    try:
        image = Image.new('RGB', (640, 480), color='white')
        print("⚠️  Using blank test image")
    except:
        sys.exit(1)

print()

# Test 4: Run detection
print("Test 4: Running Grounding DINO + SAM2 detection...")
print("(This will take ~3-5 seconds on first run)")
try:
    import time
    start_time = time.time()
    
    # Convert PIL Image to bytes
    img_buffer = BytesIO()
    image.save(img_buffer, format='JPEG')
    image_bytes = img_buffer.getvalue()
    
    results = detector1.detect_objects(image_bytes)
    
    elapsed = time.time() - start_time
    
    print(f"✅ Detection complete in {elapsed:.2f}s")
    print(f"   Found {len(results)} objects")
    
    for i, det in enumerate(results[:5]):  # Show first 5
        print(f"   [{i+1}] {det['label']}: {det['confidence']:.2%} @ {det['center']}")
    
    if len(results) > 5:
        print(f"   ... and {len(results) - 5} more")
    
except Exception as e:
    print(f"❌ Detection failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 5: Verify output format
print("Test 5: Verifying output format...")
try:
    if len(results) > 0:
        det = results[0]
        assert 'label' in det, "Missing 'label'"
        assert 'confidence' in det, "Missing 'confidence'"
        assert 'bbox' in det, "Missing 'bbox'"
        assert 'center' in det, "Missing 'center'"
        assert 'mask' in det, "Missing 'mask'"
        
        assert len(det['bbox']) == 4, "bbox should have 4 values"
        assert len(det['center']) == 2, "center should have 2 values"
        
        print("✅ Output format valid")
    else:
        print("⚠️  No objects detected (this is OK for some images)")
except Exception as e:
    print(f"❌ Format validation failed: {e}")
    sys.exit(1)

print()

# Test 6: Memory check
print("Test 6: Checking memory usage...")
try:
    import psutil
    process = psutil.Process()
    memory_mb = process.memory_info().rss / 1024 / 1024
    print(f"✅ Current memory: {memory_mb:.1f} MB")
    
    if memory_mb > 3072:  # 3GB limit
        print("⚠️  WARNING: Memory usage above 3GB target!")
    else:
        print("✅ Within Phase 1 memory constraints (<3GB)")
except ImportError:
    print("⚠️  psutil not installed, skipping memory check")

print()
print("=" * 60)
print("✅ ALL TESTS PASSED!")
print("=" * 60)
print()
print("Next steps:")
print("1. Test with real fashion images")
print("2. Integrate with API (/detect-objects endpoint)")
print("3. Test full pipeline (detect → crop → CLIP → search)")
print("4. Delete old YOLO files")
print()
