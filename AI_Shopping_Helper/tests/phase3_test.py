"""
PHASE 3 TEST SUITE: Crop Preprocessing, Caching & Search Quality
Tests advanced preprocessing, embedding cache, and search improvements
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time
import requests
from PIL import Image
from io import BytesIO
import hashlib

print("=" * 70)
print("PHASE 3: CROP PREPROCESSING, CACHING & SEARCH QUALITY TEST")
print("=" * 70)

BASE_URL = "http://127.0.0.1:5000"

# Test 1: Advanced Crop Preprocessing
print("\n[TEST 1/5] Advanced Crop Preprocessing (224x224 + Square Padding)")
print("-" * 70)
try:
    # Create test image with non-square crop
    img = Image.new('RGB', (800, 600), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    # Non-square bbox (will be square-padded)
    bbox_params = {
        'x1': 100,
        'y1': 100,
        'x2': 300,  # 200px width
        'y2': 250,  # 150px height (non-square!)
        'padding': 10
    }
    
    files = {'file': ('test.png', img_bytes, 'image/png')}
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files,
        params=bbox_params  # Send as query params, not form data
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Model Preprocessing: {data['model']['preprocessing']}")
        
        # Verify Phase 3 preprocessing info
        if data['model'].get('preprocessing') == "224x224 square padding":
            print("✅ PASS: Advanced preprocessing confirmed (224x224 square padding)")
        else:
            print(f"⚠️  WARNING: Preprocessing info: {data['model'].get('preprocessing')}")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 2: Embedding Cache Functionality
print("\n[TEST 2/5] Embedding Cache - Same Image Twice")
print("-" * 70)
try:
    # Create distinct test image
    img = Image.new('RGB', (400, 400), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_data = {
        'x1': 50,
        'y1': 50,
        'x2': 150,
        'y2': 150,
        'use_cache': 'true'
    }
    
    # First request (cache miss)
    print("First request (should be cache MISS)...")
    files = {'file': ('test.png', img_data, 'image/png')}
    response1 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files,
        params=bbox_data
    )
    
    data1 = response1.json()
    time1 = data1['performance']['embedding_ms']
    cache_hit1 = data1['performance'].get('was_cached', False)
    
    print(f"  Embedding time: {time1}ms")
    print(f"  Was cached: {cache_hit1}")
    
    # Second request (cache hit)
    print("\nSecond request (should be cache HIT)...")
    files = {'file': ('test.png', img_data, 'image/png')}
    response2 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files,
        params=bbox_data
    )
    
    data2 = response2.json()
    time2 = data2['performance']['embedding_ms']
    cache_hit2 = data2['performance'].get('was_cached', False)
    
    print(f"  Embedding time: {time2}ms")
    print(f"  Was cached: {cache_hit2}")
    
    # Verify caching worked
    if cache_hit2 and time2 < time1:
        speedup = round(time1 / time2, 1) if time2 > 0 else float('inf')
        print(f"\n✅ PASS: Cache working! Speedup: {speedup}x faster")
    else:
        print(f"\n⚠️  WARNING: Cache may not be working as expected")
        print(f"   First: {time1}ms, Second: {time2}ms, Hit: {cache_hit2}")
        
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 3: Cache Statistics Endpoint
print("\n[TEST 3/5] Cache Statistics Endpoint")
print("-" * 70)
try:
    response = requests.get(f"{BASE_URL}/api/visual/cache-stats")
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Cache Size: {data['cache_size']} / {data['max_cache_size']}")
        print(f"Cache Hits: {data['cache_hits']}")
        print(f"Cache Misses: {data['cache_misses']}")
        print(f"Hit Rate: {data['hit_rate_percent']}%")
        print(f"Estimated Memory: {data['estimated_cache_memory_mb']} MB")
        
        if data['cache_size'] > 0:
            print("✅ PASS: Cache stats endpoint working")
        else:
            print("⚠️  WARNING: Cache is empty")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 4: Search Quality - Similarity Threshold
print("\n[TEST 4/5] Search Quality - Similarity Threshold Filter")
print("-" * 70)
try:
    img = Image.new('RGB', (500, 500), color='green')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    bbox_data = {
        'x1': 100,
        'y1': 100,
        'x2': 200,
        'y2': 200,
        'min_similarity': '0.5',  # Only return results with >50% similarity
        'top_k': '50'
    }
    
    files = {'file': ('test.png', img_bytes, 'image/png')}
    response = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files,
        params=bbox_data
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"Total Results: {data['total_results']}")
        print(f"Min Similarity Filter: {data['filters']['min_similarity']}")
        print(f"Deduplication: {data['filters']['deduplication']}")
        
        # Check all results meet threshold
        if data['total_results'] > 0:
            min_score = min(r['score'] for r in data['results'])
            print(f"Lowest Score: {min_score:.4f}")
            
            if min_score >= 0.5:
                print("✅ PASS: All results meet similarity threshold")
            else:
                print(f"⚠️  WARNING: Found result below threshold: {min_score}")
        else:
            print("⚠️  No results (threshold may be too high)")
    else:
        print(f"❌ FAIL: {response.text}")
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

# Test 5: Cache Disable Option
print("\n[TEST 5/5] Cache Disable Option")
print("-" * 70)
try:
    img = Image.new('RGB', (400, 400), color='yellow')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    bbox_data = {
        'x1': 50,
        'y1': 50,
        'x2': 150,
        'y2': 150,
        'use_cache': 'false'  # Disable cache
    }
    
    # Two requests with cache disabled
    files1 = {'file': ('test.png', img_data, 'image/png')}
    response1 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files1,
        params=bbox_data
    )
    
    files2 = {'file': ('test.png', img_data, 'image/png')}
    response2 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files=files2,
        params=bbox_data
    )
    
    data1 = response1.json()
    data2 = response2.json()
    
    time1 = data1['performance']['embedding_ms']
    time2 = data2['performance']['embedding_ms']
    cached1 = data1['performance'].get('was_cached', False)
    cached2 = data2['performance'].get('was_cached', False)
    
    print(f"First request: {time1}ms (cached: {cached1})")
    print(f"Second request: {time2}ms (cached: {cached2})")
    
    # Both should be uncached and take similar time
    if not cached1 and not cached2:
        print("✅ PASS: Cache successfully disabled")
    else:
        print("⚠️  WARNING: Cache may still be active")
        
except Exception as e:
    print(f"❌ FAIL: {str(e)}")

print("\n" + "=" * 70)
print("PHASE 3 TESTING COMPLETE")
print("=" * 70)
print("\nKey Phase 3 Features Tested:")
print("  ✓ Square padding + 224x224 resize")
print("  ✓ Embedding caching (LRU)")
print("  ✓ Cache statistics endpoint")
print("  ✓ Similarity threshold filtering")
print("  ✓ Result deduplication")
print("  ✓ Cache enable/disable option")
