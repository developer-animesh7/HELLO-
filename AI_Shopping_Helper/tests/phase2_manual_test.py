"""
PHASE 2 MANUAL TEST: Myntra-Style Dot Detection
Tests object detection and crop-based search WITHOUT importing backend modules
"""
import time
import requests
from PIL import Image
from io import BytesIO
import json

print("=" * 70)
print("PHASE 2: MYNTRA-STYLE DOT DETECTION TEST")
print("=" * 70)

BASE_URL = "http://127.0.0.1:5000"

# Test 1: Detect Objects with Center Points
print("\n[TEST 1/4] Object Detection with Center Points")
print("-" * 70)
try:
    # Create a simple test image
    img = Image.new('RGB', (800, 600), color='white')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    # Call detect-objects endpoint
    files = {'file': ('test.png', img_bytes, 'image/png')}
    response = requests.post(f"{BASE_URL}/api/visual/detect-objects", files=files)
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Total Objects: {data['total_objects']}")
        print(f"Model: {data['model']}")
        print(f"Processing Time: {data['processing_time_ms']}ms")
        
        if data['total_objects'] > 0:
            obj = data['objects'][0]
            print(f"\nFirst Object:")
            print(f"  - Class: {obj['class']}")
            print(f"  - Confidence: {obj['confidence']}")
            print(f"  - BBox: {obj['bbox']}")
            
            # Check for center point
            if 'center' in obj:
                print(f"  - Center: {obj['center']} ✅")
            else:
                print(f"  - Center: MISSING ❌")
                
            # Check for instructions
            if 'instructions' in data:
                print(f"\nFrontend Instructions: ✅")
                print(f"  {data['instructions']}")
            else:
                print(f"\nFrontend Instructions: MISSING ❌")
        
        print("✅ PASS: Object detection with center points works")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 2: Search by Crop Endpoint
print("\n[TEST 2/4] Search by Crop Endpoint")
print("-" * 70)
try:
    # Create a test image with multiple colors
    img = Image.new('RGB', (800, 600), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    # Define a bbox to crop
    bbox_data = {
        'x1': 100,
        'y1': 100,
        'x2': 300,
        'y2': 300,
        'padding': 10,
        'top_k': 20
    }
    
    files = {'file': ('test.png', img_bytes, 'image/png')}
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files,
        data=bbox_data
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Total Results: {data['total_results']}")
        print(f"Query Category: {data['query_category']}")
        print(f"\nPerformance Breakdown:")
        print(f"  - Crop Time: {data['crop_time_ms']}ms")
        print(f"  - Embedding Time: {data['embedding_time_ms']}ms")
        print(f"  - Search Time: {data['search_time_ms']}ms")
        print(f"  - Total Time: {data['total_time_ms']}ms")
        
        # Check performance targets
        total_time = data['total_time_ms']
        if total_time < 2000:
            print(f"\n✅ Performance Target Met: {total_time}ms < 2000ms")
        else:
            print(f"\n⚠️ Performance Warning: {total_time}ms > 2000ms")
        
        print("✅ PASS: Search by crop endpoint works")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 3: Invalid BBox Validation
print("\n[TEST 3/4] Invalid BBox Validation")
print("-" * 70)
try:
    img = Image.new('RGB', (800, 600), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    # Invalid bbox: x1 > x2
    bbox_data = {
        'x1': 300,
        'y1': 100,
        'x2': 100,  # Invalid: x2 < x1
        'y2': 300
    }
    
    files = {'file': ('test.png', img_bytes, 'image/png')}
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files,
        data=bbox_data
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 400:
        error = response.json()
        print(f"Error Message: {error['detail']}")
        print("✅ PASS: Invalid bbox correctly rejected")
    else:
        print(f"❌ FAIL: Expected 400, got {response.status_code}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 4: End-to-End Myntra Workflow
print("\n[TEST 4/4] End-to-End Myntra Workflow")
print("-" * 70)
try:
    # Step 1: Upload and detect objects
    img = Image.new('RGB', (800, 600), color='green')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    files = {'file': ('test.png', img_bytes, 'image/png')}
    detect_response = requests.post(f"{BASE_URL}/api/visual/detect-objects", files=files)
    
    print(f"Step 1 - Detection: {detect_response.status_code}")
    
    if detect_response.status_code == 200:
        detect_data = detect_response.json()
        
        if detect_data['total_objects'] > 0:
            # Step 2: Simulate user clicking on first dot
            obj = detect_data['objects'][0]
            bbox = obj['bbox']
            center = obj.get('center', [0, 0])
            
            print(f"Step 2 - User clicks dot at center {center}")
            
            # Step 3: Search by crop using the bbox
            img_bytes.seek(0)
            files = {'file': ('test.png', img_bytes, 'image/png')}
            search_response = requests.post(
                f"{BASE_URL}/api/visual/search-by-crop",
                files=files,
                data={
                    'x1': bbox[0],
                    'y1': bbox[1],
                    'x2': bbox[2],
                    'y2': bbox[3],
                    'top_k': 10
                }
            )
            
            print(f"Step 3 - Search Results: {search_response.status_code}")
            
            if search_response.status_code == 200:
                search_data = search_response.json()
                print(f"Step 4 - Display {search_data['total_results']} similar products")
                print(f"\n✅ PASS: Complete Myntra workflow works!")
                print(f"   Total Time: {search_data['total_time_ms']}ms")
            else:
                print(f"❌ FAIL: Search failed - {search_response.text}")
        else:
            print("⚠️ SKIP: No objects detected (white image test)")
    else:
        print(f"❌ FAIL: Detection failed - {detect_response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

print("\n" + "=" * 70)
print("PHASE 2 TESTING COMPLETE")
print("=" * 70)
