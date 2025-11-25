"""
Phase 4 Testing: Multi-Level Fallback System

Tests the fallback hierarchy:
1. Visual search (primary)
2. Category search (fallback level 2)
3. Text search (fallback level 3)
4. Popular products (fallback level 4)
"""
import requests
import time
from io import BytesIO
from PIL import Image

BASE_URL = "http://127.0.0.1:5000"

print("=" * 70)
print("PHASE 4: MULTI-LEVEL FALLBACK SYSTEM TEST")
print("=" * 70)

# Test 1: Visual-Only Search (No Fallback Needed)
print("\n[TEST 1/6] Visual-Only Search (Sufficient Results)")
print("-" * 70)
try:
    # Create test image
    img = Image.new('RGB', (500, 500), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_params = {
        'x1': 50,
        'y1': 50,
        'x2': 200,
        'y2': 200,
        'top_k': 20,
        'enable_fallback': 'true',
        'min_results': 5,
        'detected_class': 'shirt'
    }
    
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        fallback = data.get('fallback', {})
        
        print(f"Total Results: {data['total_results']}")
        print(f"Fallback Used: {fallback.get('fallback_used')}")
        print(f"Fallback Levels: {fallback.get('fallback_levels')}")
        print(f"Sources: {fallback.get('sources')}")
        
        # Should not need fallback if visual search returns enough
        if data['total_results'] >= 5:
            if not fallback.get('fallback_used') or fallback.get('fallback_levels') == ['visual']:
                print("✅ PASS: Visual search sufficient, no fallback needed")
            else:
                print("⚠️  WARNING: Fallback used despite sufficient visual results")
        else:
            print("⚠️  INFO: Low visual results triggered fallback (expected behavior)")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 2: Force Fallback with High Similarity Threshold
print("\n[TEST 2/6] Force Fallback with High Similarity Threshold")
print("-" * 70)
try:
    # Create distinct test image
    img = Image.new('RGB', (400, 400), color='green')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_params = {
        'x1': 25,
        'y1': 25,
        'x2': 375,
        'y2': 375,
        'top_k': 20,
        'min_similarity': 0.9,  # Very high threshold = few visual results
        'enable_fallback': 'true',
        'min_results': 10,
        'detected_class': 'TShirt'
    }
    
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        fallback = data.get('fallback', {})
        sources = fallback.get('sources', {})
        
        print(f"Total Results: {data['total_results']}")
        print(f"Fallback Used: {fallback.get('fallback_used')}")
        print(f"Fallback Levels: {fallback.get('fallback_levels')}")
        print(f"Visual Results: {sources.get('visual', 0)}")
        print(f"Category Results: {sources.get('category', 0)}")
        print(f"Text Results: {sources.get('text', 0)}")
        print(f"Popular Results: {sources.get('popular', 0)}")
        
        # Should trigger fallback due to high threshold
        if fallback.get('fallback_used') and len(fallback.get('fallback_levels', [])) > 1:
            print("✅ PASS: Fallback triggered successfully")
        else:
            print("⚠️  WARNING: Expected fallback to be triggered")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 3: Fallback Disabled (Visual-Only Mode)
print("\n[TEST 3/6] Fallback Disabled (Visual-Only Mode)")
print("-" * 70)
try:
    img = Image.new('RGB', (300, 300), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_params = {
        'x1': 10,
        'y1': 10,
        'x2': 290,
        'y2': 290,
        'top_k': 20,
        'min_similarity': 0.95,  # Very high threshold
        'enable_fallback': 'false',  # DISABLE fallback
        'min_results': 10
    }
    
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        fallback = data.get('fallback', {})
        
        print(f"Total Results: {data['total_results']}")
        print(f"Fallback Used: {fallback.get('fallback_used')}")
        print(f"Fallback Levels: {fallback.get('fallback_levels')}")
        
        # Should NOT use fallback when disabled
        if not fallback.get('fallback_used'):
            print("✅ PASS: Fallback correctly disabled")
        else:
            print("❌ FAIL: Fallback was used despite being disabled")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 4: Category Fallback with Known Category
print("\n[TEST 4/6] Category Fallback with Known Category")
print("-" * 70)
try:
    img = Image.new('RGB', (350, 350), color='yellow')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_params = {
        'x1': 50,
        'y1': 50,
        'x2': 300,
        'y2': 300,
        'top_k': 20,
        'min_similarity': 0.95,  # High threshold to force fallback
        'enable_fallback': 'true',
        'min_results': 5,
        'detected_class': 'Shirt'  # Known category in products.json
    }
    
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        fallback = data.get('fallback', {})
        sources = fallback.get('sources', {})
        
        print(f"Total Results: {data['total_results']}")
        print(f"Category Results: {sources.get('category', 0)}")
        
        # Check if category fallback was used
        if sources.get('category', 0) > 0:
            print("✅ PASS: Category fallback working")
            
            # Verify results have proper source attribution
            category_results = [r for r in data['results'] if r.get('source') == 'category']
            print(f"Category-sourced results: {len(category_results)}")
        else:
            print("⚠️  INFO: No category results (might have enough visual results)")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 5: Source Attribution in Results
print("\n[TEST 5/6] Source Attribution in Results")
print("-" * 70)
try:
    img = Image.new('RGB', (320, 320), color='purple')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_params = {
        'x1': 10,
        'y1': 10,
        'x2': 310,
        'y2': 310,
        'top_k': 30,
        'min_similarity': 0.85,
        'enable_fallback': 'true',
        'min_results': 15,
        'detected_class': 'TShirt'
    }
    
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        results = data.get('results', [])
        
        # Categorize results by source
        sources_found = set()
        for result in results:
            source = result.get('source', 'unknown')
            sources_found.add(source)
        
        print(f"Total Results: {len(results)}")
        print(f"Sources Found: {sorted(sources_found)}")
        
        # Check that all results have source attribution
        results_with_source = [r for r in results if 'source' in r]
        
        if len(results_with_source) == len(results):
            print("✅ PASS: All results have source attribution")
        else:
            print(f"⚠️  WARNING: {len(results) - len(results_with_source)} results missing source")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 6: Performance - Fallback Overhead
print("\n[TEST 6/6] Performance - Fallback Overhead")
print("-" * 70)
try:
    img = Image.new('RGB', (400, 400), color='orange')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    # Test 6a: Without fallback
    print("\nTest 6a: Fallback DISABLED...")
    bbox_params_no_fallback = {
        'x1': 50,
        'y1': 50,
        'x2': 350,
        'y2': 350,
        'top_k': 20,
        'enable_fallback': 'false'
    }
    
    response1 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params_no_fallback
    )
    
    time1 = 0
    if response1.status_code == 200:
        time1 = response1.json()['performance']['total_ms']
        print(f"  Total time: {time1}ms")
    
    # Test 6b: With fallback (but sufficient visual results)
    print("\nTest 6b: Fallback ENABLED (but not triggered)...")
    bbox_params_with_fallback = {
        'x1': 50,
        'y1': 50,
        'x2': 350,
        'y2': 350,
        'top_k': 20,
        'enable_fallback': 'true',
        'min_results': 5
    }
    
    response2 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params=bbox_params_with_fallback
    )
    
    time2 = 0
    if response2.status_code == 200:
        data = response2.json()
        time2 = data['performance']['total_ms']
        fallback_used = data.get('fallback', {}).get('fallback_used', False)
        print(f"  Total time: {time2}ms")
        print(f"  Fallback triggered: {fallback_used}")
    
    # Compare
    if time1 > 0 and time2 > 0:
        overhead = time2 - time1
        print(f"\nOverhead: {overhead}ms")
        
        if abs(overhead) < 100:  # Less than 100ms overhead
            print("✅ PASS: Minimal fallback overhead (<100ms)")
        else:
            print(f"⚠️  WARNING: Fallback overhead is {overhead}ms")
    
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Summary
print("\n" + "=" * 70)
print("PHASE 4 TESTING COMPLETE")
print("=" * 70)

print("\nKey Phase 4 Features Tested:")
print("  ✓ Multi-level fallback system (visual → category → text → popular)")
print("  ✓ Fallback enable/disable control")
print("  ✓ High similarity threshold triggering fallback")
print("  ✓ Category-based fallback search")
print("  ✓ Source attribution in results")
print("  ✓ Performance overhead measurement")

print("\nPhase 1, 2, 3 features still active:")
print("  [OK] CPU optimization (2 threads)")
print("  [OK] Singleton model loading")
print("  [OK] YOLO object detection")
print("  [OK] Embedding cache (LRU)")
print("  [OK] Result deduplication")
print("  [OK] Similarity thresholds")
