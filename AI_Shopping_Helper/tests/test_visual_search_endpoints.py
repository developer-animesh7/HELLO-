"""
Test script for Visual Search Endpoints
Tests the complete visual search pipeline with a test image
"""
import requests
import sys
from pathlib import Path

BASE_URL = "http://localhost:5000"

def test_health():
    """Test health endpoint"""
    print("\n" + "="*60)
    print("1. Testing Health Endpoint")
    print("="*60)
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        response.raise_for_status()
        data = response.json()
        
        print(f"✅ Status: {data['status']}")
        print(f"   Memory Usage: {data['memory_usage_mb']} MB")
        print(f"   CPU: {data['cpu_percent']}%")
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False


def test_detect_objects(image_path):
    """Test object detection endpoint"""
    print("\n" + "="*60)
    print("2. Testing Object Detection Endpoint")
    print("="*60)
    
    if not Path(image_path).exists():
        print(f"❌ Image file not found: {image_path}")
        return False, None
    
    try:
        with open(image_path, 'rb') as f:
            files = {'file': ('test.jpg', f, 'image/jpeg')}
            params = {'confidence': 0.25, 'max_detections': 50}
            
            print(f"   Uploading: {image_path}")
            response = requests.post(
                f"{BASE_URL}/api/visual/detect-objects",
                files=files,
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            print(f"✅ Detection successful!")
            print(f"   Model: {data['model']}")
            print(f"   Device: {data['device']}")
            print(f"   Objects detected: {data['total_objects']}")
            print(f"   Processing time: {data['processing_time_ms']} ms")
            
            if data['objects']:
                print(f"\n   Top objects:")
                for i, obj in enumerate(data['objects'][:5], 1):
                    print(f"   {i}. {obj['class']} ({obj['confidence']:.2%})")
            
            return True, data
    except Exception as e:
        print(f"❌ Object detection failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Response: {e.response.text}")
        return False, None


def test_visual_search(image_path):
    """Test visual search endpoint"""
    print("\n" + "="*60)
    print("3. Testing Visual Search Endpoint (Full Image)")
    print("="*60)
    
    if not Path(image_path).exists():
        print(f"❌ Image file not found: {image_path}")
        return False
    
    try:
        with open(image_path, 'rb') as f:
            files = {'file': ('test.jpg', f, 'image/jpeg')}
            params = {'top_k': 20}
            
            print(f"   Uploading: {image_path}")
            response = requests.post(
                f"{BASE_URL}/api/visual/visual-search",
                files=files,
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            print(f"✅ Visual search successful!")
            print(f"   Total results: {data['total_results']}")
            print(f"   Performance:")
            print(f"      - Total: {data['performance']['total_ms']} ms")
            print(f"      - Embedding: {data['performance']['embedding_ms']} ms")
            print(f"      - Search: {data['performance']['search_ms']} ms")
            
            if data['product_ids']:
                print(f"\n   Top 10 Product IDs:")
                for i, (pid, score) in enumerate(zip(data['product_ids'][:10], data['similarity_scores'][:10]), 1):
                    print(f"   {i}. Product ID: {pid} (Score: {score:.4f})")
                
                # Check if results are sorted
                scores = data['similarity_scores']
                is_sorted = all(scores[i] >= scores[i+1] for i in range(len(scores)-1))
                if is_sorted:
                    print(f"\n   ✅ Results are correctly sorted by score (descending)")
                else:
                    print(f"\n   ⚠️  Warning: Results may not be sorted!")
            else:
                print(f"\n   ⚠️  No results found")
            
            return True
    except Exception as e:
        print(f"❌ Visual search failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Response: {e.response.text}")
        return False


def test_visual_search_with_bbox(image_path, bbox=None):
    """Test visual search with bounding box"""
    print("\n" + "="*60)
    print("4. Testing Visual Search with Bounding Box")
    print("="*60)
    
    if not bbox:
        print("   ⏭️  Skipping (no bbox provided)")
        return True
    
    if not Path(image_path).exists():
        print(f"❌ Image file not found: {image_path}")
        return False
    
    try:
        with open(image_path, 'rb') as f:
            files = {'file': ('test.jpg', f, 'image/jpeg')}
            data = {'bbox': str(bbox), 'top_k': 20}
            
            print(f"   Uploading: {image_path}")
            print(f"   BBox: {bbox}")
            response = requests.post(
                f"{BASE_URL}/api/visual/visual-search",
                files=files,
                data=data
            )
            response.raise_for_status()
            result = response.json()
            
            print(f"✅ Visual search with bbox successful!")
            print(f"   Total results: {result['total_results']}")
            print(f"   Performance:")
            print(f"      - Total: {result['performance']['total_ms']} ms")
            if 'crop_ms' in result['performance']:
                print(f"      - Crop: {result['performance']['crop_ms']} ms")
            print(f"      - Embedding: {result['performance']['embedding_ms']} ms")
            print(f"      - Search: {result['performance']['search_ms']} ms")
            
            if result['product_ids']:
                print(f"\n   Top 5 Product IDs:")
                for i, (pid, score) in enumerate(zip(result['product_ids'][:5], result['similarity_scores'][:5]), 1):
                    print(f"   {i}. Product ID: {pid} (Score: {score:.4f})")
            
            return True
    except Exception as e:
        print(f"❌ Visual search with bbox failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Response: {e.response.text}")
        return False


def main():
    print("\n" + "="*60)
    print("VISUAL SEARCH ENDPOINT TESTING")
    print("="*60)
    
    # Get image path from args or use default
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        # Try to find a test image
        test_images = [
            "test_images/smartphone.jpg",
            "test_images/laptop.jpg",
            "images/test.jpg",
            "yolov8n.pt"  # Just to show an example, won't work with .pt file
        ]
        
        image_path = None
        for img in test_images:
            if Path(img).exists():
                image_path = img
                break
        
        if not image_path:
            print("\n❌ No test image found!")
            print("   Usage: python test_visual_search_endpoints.py <image_path>")
            print("\n   Or place a test image in one of these locations:")
            for img in test_images:
                print(f"   - {img}")
            return
    
    print(f"\nUsing test image: {image_path}\n")
    
    # Run tests
    results = []
    
    # 1. Health check
    results.append(("Health Check", test_health()))
    
    # 2. Object detection
    bbox = None
    success, detection_data = test_detect_objects(image_path)
    results.append(("Object Detection", success))
    
    if success and detection_data and detection_data.get('objects'):
        # Use first detected object's bbox for next test
        bbox = detection_data['objects'][0]['bbox']
    
    # 3. Visual search (full image)
    results.append(("Visual Search (Full)", test_visual_search(image_path)))
    
    # 4. Visual search with bbox
    results.append(("Visual Search (BBox)", test_visual_search_with_bbox(image_path, bbox)))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    all_passed = all(result[1] for result in results)
    
    print("\n" + "="*60)
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
        print("="*60)
        print("\nNext steps:")
        print("1. Start frontend: cd frontend-nextjs && npm run dev")
        print("2. Open browser: http://localhost:3000")
        print("3. Go to Visual Search page")
        print("4. Upload an image and test the full workflow")
    else:
        print("⚠️  SOME TESTS FAILED")
        print("="*60)
        print("\nPlease check the errors above and fix them before proceeding.")
    
    print()


if __name__ == "__main__":
    main()
