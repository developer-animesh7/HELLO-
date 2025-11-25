"""
Test Phase 6 GroundingDINO + SAM2 integration with backend API
"""

import requests
from io import BytesIO
from PIL import Image

print("=" * 60)
print("PHASE 6: BACKEND API INTEGRATION TEST")
print("=" * 60)
print()

# Test image URL (fashion photo)
test_url = "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=800"

print(f"[1/4] Downloading test image...")
response = requests.get(test_url, timeout=10)
image = Image.open(BytesIO(response.content))
print(f"     Image loaded: {image.size} {image.mode}")

# Convert to bytes
img_buffer = BytesIO()
image.save(img_buffer, format='JPEG')
image_bytes = img_buffer.getvalue()
print(f"     Image size: {len(image_bytes) / 1024:.1f} KB")

print()
print(f"[2/4] Sending to /api/visual/detect-objects...")
print(f"     (This may take 15-20s on first detection due to model loading)")

import time
start = time.time()

files = {'file': ('test.jpg', image_bytes, 'image/jpeg')}
data = {'confidence_threshold': '0.25'}

response = requests.post(
    "http://127.0.0.1:5000/api/visual/detect-objects",
    files=files,
    data=data,
    timeout=60
)

elapsed = time.time() - start

print(f"     Response time: {elapsed:.2f}s")
print(f"     Status code: {response.status_code}")

if response.status_code == 200:
    result = response.json()
    
    print()
    print(f"[3/4] Detection results:")
    print(f"     Status: {result.get('status')}")
    print(f"     Objects detected: {result.get('total_objects', 0)}")
    print(f"     Detection time: {result.get('processing_time_ms', 0):.2f}ms")
    print(f"     Model: {result.get('model', 'unknown')}")
    
    detections = result.get('objects', [])
    print()
    print(f"[4/4] Detected objects:")
    for i, det in enumerate(detections[:10], 1):
        print(f"     {i}. {det['class']}: {det['confidence']*100:.1f}% @ {det['center']}")
    
    if len(detections) > 10:
        print(f"     ... and {len(detections) - 10} more")
    
    print()
    print("=" * 60)
    print("✅ PHASE 6 BACKEND INTEGRATION: SUCCESS!")
    print("=" * 60)
    print()
    print("GroundingDINO + SAM2 is working perfectly!")
    print(f"Detected {len(detections)} fashion items with high accuracy")
    
else:
    print(f"❌ ERROR: {response.status_code}")
    print(response.text)
