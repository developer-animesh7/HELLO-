"""
Phase 6: Test with actual fashion image
"""

import os
import sys
from PIL import Image
import requests
from io import BytesIO

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

print("=" * 60)
print("PHASE 6: FASHION IMAGE DETECTION TEST")
print("=" * 60)
print()

from backend.ai.visual_search.grounding_dino_sam2_detector import get_detector

# Initialize detector
detector = get_detector()

# Test with fashion-specific image
fashion_urls = [
    # Woman wearing shirt and jeans
    "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=800",
    # Man in t-shirt
    "https://images.unsplash.com/photo-1618886614638-80e3c103d31a?w=800",
    # Shoes
    "https://images.unsplash.com/photo-1549298916-b41d501d3772?w=800",
]

for idx, url in enumerate(fashion_urls, 1):
    print(f"\n[Test {idx}/{len(fashion_urls)}] Loading image from: {url[:60]}...")
    
    try:
        response = requests.get(url, timeout=10)
        image = Image.open(BytesIO(response.content))
        print(f"  Image loaded: {image.size} {image.mode}")
        
        # Convert to bytes
        img_buffer = BytesIO()
        image.save(img_buffer, format='JPEG')
        image_bytes = img_buffer.getvalue()
        
        # Test with lower threshold for more detections
        print("  Running detection (threshold=0.25)...")
        results = detector.detect_objects(
            image_bytes,
            confidence_threshold=0.25  # Lower threshold
        )
        
        print(f"  Found {len(results)} objects:")
        for i, det in enumerate(results[:10], 1):
            print(f"    {i}. {det['class']}: {det['confidence']:.1%} @ center {det['center']}")
        
        if len(results) > 10:
            print(f"    ... and {len(results) - 10} more")
        
        if len(results) == 0:
            print("    [WARNING] No objects detected!")
            print("    Trying with even lower threshold (0.15)...")
            results = detector.detect_objects(
                image_bytes,
                confidence_threshold=0.15
            )
            print(f"    Found {len(results)} objects at 0.15 threshold")
            for i, det in enumerate(results[:5], 1):
                print(f"      {i}. {det['class']}: {det['confidence']:.1%}")
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()

print()
print("=" * 60)
print("TEST COMPLETE")
print("=" * 60)
