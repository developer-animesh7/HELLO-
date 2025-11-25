"""Quick test to verify backend is responding to object detection requests"""
import requests
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:5000"

print("🧪 Testing Backend Object Detection\n")

# Test 1: Check YOLO status
print("1️⃣ Testing YOLO Status...")
try:
    response = requests.get(f"{BASE_URL}/api/visual/yolo-status", timeout=5)
    print(f"   Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Model: {data['model']}")
        print(f"   ✅ Classes: {data['classes']}")
        print(f"   ✅ Device: {data['device']}")
        print(f"   ✅ Is Loaded: {data['is_loaded']}")
    else:
        print(f"   ❌ Failed: {response.text}")
except Exception as e:
    print(f"   ❌ Error: {e}")

print()

# Test 2: Check if we have a test image
print("2️⃣ Finding test image...")
test_images = [
    "test_image.jpg",
    "test_image.png", 
    "sample.jpg",
    "sample.png"
]

test_image_path = None
for img in test_images:
    if Path(img).exists():
        test_image_path = img
        break

if not test_image_path:
    print("   ⚠️  No test image found. Create one of these files:")
    for img in test_images:
        print(f"      - {img}")
    print("   Skipping detection test...")
else:
    print(f"   ✅ Found: {test_image_path}")
    
    # Test 3: Test object detection
    print()
    print("3️⃣ Testing Object Detection...")
    try:
        with open(test_image_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(
                f"{BASE_URL}/api/visual/detect-objects",
                files=files,
                timeout=30
            )
        
        print(f"   Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Status: {data['status']}")
            print(f"   ✅ Objects Detected: {data['total_objects']}")
            print(f"   ✅ Processing Time: {data['processing_time_ms']}ms")
            print(f"   ✅ Model: {data['model']}")
            
            if data['total_objects'] > 0:
                print("\n   📦 Detected Objects:")
                for i, obj in enumerate(data['objects'][:5], 1):  # Show first 5
                    print(f"      {i}. {obj['class']} ({obj['confidence']*100:.1f}%)")
                if data['total_objects'] > 5:
                    print(f"      ... and {data['total_objects'] - 5} more")
        else:
            print(f"   ❌ Failed: {response.text}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

print("\n" + "="*60)
print("💡 If detection works here but fails in browser:")
print("   1. Check browser console (F12) for CORS errors")
print("   2. Verify frontend is using correct URL")
print("   3. Check network tab for actual request/response")
print("="*60)
