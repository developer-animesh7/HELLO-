"""
Quick test to verify object detection works.
Downloads a test image and sends to backend.
"""
import requests
from io import BytesIO
from PIL import Image

print("\n" + "="*70)
print("TESTING OBJECT DETECTION")
print("="*70)

# Create a simple test image (solid color rectangle)
print("\n[1/3] Creating test image...")
img = Image.new('RGB', (640, 480), color='red')
img_bytes = BytesIO()
img.save(img_bytes, format='JPEG')
img_bytes.seek(0)
print("✅ Test image created (640x480)")

# Test health endpoint
print("\n[2/3] Checking backend health...")
try:
    health = requests.get("http://localhost:5000/health", timeout=5)
    health_data = health.json()
    print(f"✅ Backend healthy: {health_data['memory_usage_mb']} MB")
except Exception as e:
    print(f"❌ Backend not responding: {e}")
    exit(1)

# Test object detection
print("\n[3/3] Testing object detection...")
try:
    files = {'file': ('test.jpg', img_bytes, 'image/jpeg')}
    response = requests.post(
        "http://localhost:5000/api/visual/detect-objects",
        files=files,
        params={'confidence': 0.25, 'max_detections': 50},
        timeout=30
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Detection successful!")
        print(f"   Status: {data['status']}")
        print(f"   Objects detected: {data['total_objects']}")
        print(f"   Processing time: {data['processing_time_ms']} ms")
        print(f"   Model: {data['model']}")
        
        if data['objects']:
            print(f"\n   Detected objects:")
            for i, obj in enumerate(data['objects'][:5], 1):
                print(f"   {i}. {obj['class']} ({obj['confidence']:.2%})")
        else:
            print("\n   No objects detected (this is OK for solid color image)")
            
    else:
        print(f"❌ Detection failed: {response.status_code}")
        print(f"   Response: {response.text}")
        
except requests.Timeout:
    print("❌ Request timed out (backend took > 30 seconds)")
    print("   This means YOLO model is loading for first time")
    print("   Try again in a few seconds...")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "="*70)
print("TEST COMPLETE")
print("="*70)
print("\nIf this worked, your backend object detection is functional!")
print("Now try uploading a real product image in the browser.")
print("\n")
