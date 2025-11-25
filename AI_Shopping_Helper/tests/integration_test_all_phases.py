"""
COMPREHENSIVE INTEGRATION TEST: Phases 1-4
Validates all features working together
"""
import requests
import time
from io import BytesIO
from PIL import Image
import json

BASE_URL = "http://127.0.0.1:5000"

print("=" * 80)
print("COMPREHENSIVE INTEGRATION TEST: PHASES 1-4")
print("=" * 80)

# Track results
results = {
    "phase1": {"tests": 0, "passed": 0, "failed": 0},
    "phase2": {"tests": 0, "passed": 0, "failed": 0},
    "phase3": {"tests": 0, "passed": 0, "failed": 0},
    "phase4": {"tests": 0, "passed": 0, "failed": 0}
}

def test_pass(phase, msg):
    results[phase]["tests"] += 1
    results[phase]["passed"] += 1
    print(f"[PASS] {msg}")

def test_fail(phase, msg):
    results[phase]["tests"] += 1
    results[phase]["failed"] += 1
    print(f"[FAIL] {msg}")

# ============================================================================
# PHASE 1: CPU/RAM OPTIMIZATION
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 1: CPU/RAM OPTIMIZATION TESTS")
print("=" * 80)

# Test 1.1: Health Check
print("\n[1.1] Server Health & Memory")
print("-" * 80)
try:
    r = requests.get(f"{BASE_URL}/health")
    if r.status_code == 200:
        health = r.json()
        print(f"Status: {health['status']}")
        print(f"Memory: {health['memory_usage_mb']} MB")
        
        if health['status'] == 'healthy':
            test_pass("phase1", "Server healthy")
        else:
            test_fail("phase1", "Server unhealthy")
            
        if health['memory_usage_mb'] < 3000:  # Under 3GB
            test_pass("phase1", f"Memory under control ({health['memory_usage_mb']} MB)")
        else:
            test_fail("phase1", f"Memory too high ({health['memory_usage_mb']} MB)")
    else:
        test_fail("phase1", f"Health check failed: {r.status_code}")
except Exception as e:
    test_fail("phase1", f"Health check error: {e}")

# Test 1.2: CPU Thread Limiting
print("\n[1.2] CPU Thread Configuration")
print("-" * 80)
try:
    r = requests.get(f"{BASE_URL}/api/visual/search_status")
    if r.status_code == 200:
        status = r.json()
        print(f"CPU Threads: {status.get('cpu_threads', 'N/A')}")
        
        if status.get('cpu_threads') == 2:
            test_pass("phase1", "CPU threads limited to 2")
        else:
            test_fail("phase1", f"CPU threads incorrect: {status.get('cpu_threads')}")
    else:
        test_fail("phase1", "Could not get search status")
except Exception as e:
    test_fail("phase1", f"Thread check error: {e}")

# ============================================================================
# PHASE 2: MYNTRA-STYLE DOTS (YOLO DETECTION)
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 2: MYNTRA-STYLE DOTS TESTS")
print("=" * 80)

# Test 2.1: Object Detection
print("\n[2.1] YOLO Object Detection")
print("-" * 80)
try:
    img = Image.new('RGB', (600, 600), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)
    
    r = requests.post(
        f"{BASE_URL}/api/visual/detect-objects",
        files={'file': ('test.jpg', img_bytes, 'image/jpeg')}
    )
    
    if r.status_code == 200:
        data = r.json()
        print(f"Total Objects: {data['total_objects']}")
        print(f"Detection Time: {data['processing_time_ms']}ms")
        
        if 'objects' in data and isinstance(data['objects'], list):
            test_pass("phase2", "Object detection working")
        else:
            test_fail("phase2", "Object detection malformed response")
            
        if data['processing_time_ms'] < 3000:  # Under 3 seconds
            test_pass("phase2", f"Detection fast ({data['processing_time_ms']}ms)")
        else:
            test_fail("phase2", f"Detection slow ({data['processing_time_ms']}ms)")
        
        # Check for center points
        if data['total_objects'] > 0 and 'center' in data['objects'][0]:
            test_pass("phase2", "Center points calculated (Myntra-style dots)")
        elif data['total_objects'] == 0:
            test_pass("phase2", "No objects detected (normal for solid color)")
        else:
            test_fail("phase2", "Center points missing")
    else:
        test_fail("phase2", f"Detection failed: {r.status_code}")
except Exception as e:
    test_fail("phase2", f"Detection error: {e}")

# Test 2.2: Search by Crop Endpoint
print("\n[2.2] Search by Crop Endpoint")
print("-" * 80)
try:
    img = Image.new('RGB', (500, 500), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={'x1': 50, 'y1': 50, 'x2': 200, 'y2': 200}
    )
    
    if r.status_code == 200:
        data = r.json()
        print(f"Results: {data['total_results']}")
        print(f"Total Time: {data['performance']['total_ms']}ms")
        
        test_pass("phase2", "/search-by-crop endpoint working")
        
        if 'bbox_used' in data and data['bbox_used'] == [50, 50, 200, 200]:
            test_pass("phase2", "Bbox coordinates processed correctly")
        else:
            test_fail("phase2", "Bbox coordinates incorrect")
    else:
        test_fail("phase2", f"Search by crop failed: {r.status_code}")
except Exception as e:
    test_fail("phase2", f"Search by crop error: {e}")

# ============================================================================
# PHASE 3: PREPROCESSING, CACHING & QUALITY
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 3: PREPROCESSING, CACHING & QUALITY TESTS")
print("=" * 80)

# Test 3.1: Advanced Preprocessing
print("\n[3.1] Advanced Crop Preprocessing (224x224 square padding)")
print("-" * 80)
try:
    img = Image.new('RGB', (400, 400), color='green')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={'x1': 100, 'y1': 100, 'x2': 300, 'y2': 250}  # Non-square
    )
    
    if r.status_code == 200:
        data = r.json()
        preprocessing = data.get('model', {}).get('preprocessing')
        print(f"Preprocessing: {preprocessing}")
        
        if preprocessing == "224x224 square padding":
            test_pass("phase3", "Square padding + 224x224 resize active")
        else:
            test_fail("phase3", f"Preprocessing incorrect: {preprocessing}")
    else:
        test_fail("phase3", f"Preprocessing test failed: {r.status_code}")
except Exception as e:
    test_fail("phase3", f"Preprocessing error: {e}")

# Test 3.2: Embedding Cache
print("\n[3.2] Embedding Cache Performance")
print("-" * 80)
try:
    # Clear cache first
    requests.post(f"{BASE_URL}/api/visual/cache-clear")
    
    img = Image.new('RGB', (350, 350), color='yellow')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    # First request (cache miss)
    r1 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={'x1': 50, 'y1': 50, 'x2': 300, 'y2': 300, 'use_cache': 'true'}
    )
    
    if r1.status_code == 200:
        time1 = r1.json()['performance']['embedding_ms']
        cached1 = r1.json()['performance']['was_cached']
        print(f"First request: {time1}ms (cached: {cached1})")
        
        # Second request (cache hit)
        r2 = requests.post(
            f"{BASE_URL}/api/visual/search-by-crop",
            files={'file': ('test.png', img_data, 'image/png')},
            params={'x1': 50, 'y1': 50, 'x2': 300, 'y2': 300, 'use_cache': 'true'}
        )
        
        if r2.status_code == 200:
            time2 = r2.json()['performance']['embedding_ms']
            cached2 = r2.json()['performance']['was_cached']
            print(f"Second request: {time2}ms (cached: {cached2})")
            
            if cached2 and time2 < time1:
                speedup = round(time1 / max(time2, 0.1), 1)
                test_pass("phase3", f"Cache working ({speedup}x speedup)")
            else:
                test_fail("phase3", "Cache not working optimally")
        else:
            test_fail("phase3", "Second request failed")
    else:
        test_fail("phase3", "Cache test failed")
except Exception as e:
    test_fail("phase3", f"Cache error: {e}")

# Test 3.3: Cache Stats Endpoint
print("\n[3.3] Cache Statistics Endpoint")
print("-" * 80)
try:
    r = requests.get(f"{BASE_URL}/api/visual/cache-stats")
    if r.status_code == 200:
        stats = r.json()
        print(f"Cache Size: {stats['cache_size']} / {stats['max_cache_size']}")
        print(f"Hit Rate: {stats['hit_rate_percent']}%")
        
        test_pass("phase3", "Cache stats endpoint working")
        
        if stats['cache_size'] > 0:
            test_pass("phase3", f"Cache populated ({stats['cache_size']} entries)")
        else:
            print("[INFO] Cache empty (acceptable)")
    else:
        test_fail("phase3", "Cache stats endpoint failed")
except Exception as e:
    test_fail("phase3", f"Cache stats error: {e}")

# Test 3.4: Similarity Threshold
print("\n[3.4] Similarity Threshold Filtering")
print("-" * 80)
try:
    img = Image.new('RGB', (300, 300), color='purple')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={'x1': 50, 'y1': 50, 'x2': 250, 'y2': 250, 'min_similarity': 0.4}
    )
    
    if r.status_code == 200:
        data = r.json()
        min_sim = data.get('filters', {}).get('min_similarity')
        print(f"Min Similarity: {min_sim}")
        
        if min_sim == 0.4:
            test_pass("phase3", "Similarity threshold parameter working")
        else:
            test_fail("phase3", f"Similarity threshold incorrect: {min_sim}")
            
        # Check if results meet threshold
        if data['total_results'] > 0:
            min_score = min([r['score'] for r in data['results']])
            print(f"Lowest Score: {min_score:.4f}")
            
            if min_score >= 0.4:
                test_pass("phase3", "All results meet threshold")
            else:
                test_fail("phase3", f"Result below threshold: {min_score}")
        else:
            print("[INFO] No results (threshold may be high)")
    else:
        test_fail("phase3", "Threshold test failed")
except Exception as e:
    test_fail("phase3", f"Threshold error: {e}")

# ============================================================================
# PHASE 4: MULTI-LEVEL FALLBACK
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 4: MULTI-LEVEL FALLBACK TESTS")
print("=" * 80)

# Test 4.1: Fallback Metadata
print("\n[4.1] Fallback Metadata in Response")
print("-" * 80)
try:
    img = Image.new('RGB', (400, 400), color='orange')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={
            'x1': 50, 'y1': 50, 'x2': 350, 'y2': 350,
            'enable_fallback': 'true',
            'min_results': 5
        }
    )
    
    if r.status_code == 200:
        data = r.json()
        
        if 'fallback' in data:
            test_pass("phase4", "Fallback metadata present")
            
            fallback = data['fallback']
            print(f"Fallback Used: {fallback.get('fallback_used')}")
            print(f"Levels: {fallback.get('fallback_levels')}")
            print(f"Sources: {fallback.get('sources')}")
            
            if 'fallback_levels' in fallback and 'sources' in fallback:
                test_pass("phase4", "Fallback metadata complete")
            else:
                test_fail("phase4", "Fallback metadata incomplete")
        else:
            test_fail("phase4", "Fallback metadata missing")
    else:
        test_fail("phase4", "Fallback test failed")
except Exception as e:
    test_fail("phase4", f"Fallback error: {e}")

# Test 4.2: Force Fallback Trigger
print("\n[4.2] Fallback Triggering with High Threshold")
print("-" * 80)
try:
    img = Image.new('RGB', (380, 380), color='cyan')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={
            'x1': 25, 'y1': 25, 'x2': 355, 'y2': 355,
            'min_similarity': 0.95,  # Very high = force fallback
            'enable_fallback': 'true',
            'min_results': 10,
            'detected_class': 'Shirt'
        }
    )
    
    if r.status_code == 200:
        data = r.json()
        fallback = data.get('fallback', {})
        
        if fallback.get('fallback_used'):
            test_pass("phase4", "Fallback triggered successfully")
            
            levels = fallback.get('fallback_levels', [])
            if len(levels) > 1:
                test_pass("phase4", f"Multi-level fallback: {levels}")
            else:
                print(f"[INFO] Single level: {levels}")
        else:
            # Might have enough visual results
            visual_count = fallback.get('sources', {}).get('visual', 0)
            if visual_count >= 10:
                test_pass("phase4", f"Fallback not needed ({visual_count} visual results)")
            else:
                test_fail("phase4", "Fallback should have triggered")
    else:
        test_fail("phase4", "Fallback trigger test failed")
except Exception as e:
    test_fail("phase4", f"Fallback trigger error: {e}")

# Test 4.3: Fallback Disable
print("\n[4.3] Fallback Disable (Phase 3 Compatibility)")
print("-" * 80)
try:
    img = Image.new('RGB', (320, 320), color='magenta')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={
            'x1': 50, 'y1': 50, 'x2': 270, 'y2': 270,
            'enable_fallback': 'false',  # DISABLED
            'min_similarity': 0.95
        }
    )
    
    if r.status_code == 200:
        data = r.json()
        fallback = data.get('fallback', {})
        
        if not fallback.get('fallback_used'):
            test_pass("phase4", "Fallback correctly disabled")
        else:
            test_fail("phase4", "Fallback activated despite being disabled")
            
        # Check filters
        filters = data.get('filters', {})
        if filters.get('fallback_enabled') == False:
            test_pass("phase4", "Fallback flag correct in response")
        else:
            test_fail("phase4", "Fallback flag incorrect")
    else:
        test_fail("phase4", "Fallback disable test failed")
except Exception as e:
    test_fail("phase4", f"Fallback disable error: {e}")

# Test 4.4: Source Attribution
print("\n[4.4] Result Source Attribution")
print("-" * 80)
try:
    img = Image.new('RGB', (360, 360), color='brown')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={
            'x1': 30, 'y1': 30, 'x2': 330, 'y2': 330,
            'top_k': 20,
            'enable_fallback': 'true',
            'min_results': 10
        }
    )
    
    if r.status_code == 200:
        data = r.json()
        res_list = data.get('results', [])
        
        if res_list:
            sources = set([r.get('source') for r in res_list if 'source' in r])
            print(f"Sources found: {sorted(sources)}")
            
            if len(res_list) == len([r for r in res_list if 'source' in r]):
                test_pass("phase4", "All results have source attribution")
            else:
                test_fail("phase4", "Some results missing source")
        else:
            print("[INFO] No results to check source attribution")
    else:
        test_fail("phase4", "Source attribution test failed")
except Exception as e:
    test_fail("phase4", f"Source attribution error: {e}")

# ============================================================================
# INTEGRATION TEST: All Features Together
# ============================================================================
print("\n" + "=" * 80)
print("INTEGRATION: ALL FEATURES TOGETHER")
print("=" * 80)

print("\n[INT-1] Full Pipeline: Detect -> Crop -> Search with All Features")
print("-" * 80)
try:
    # Step 1: Detect objects
    img = Image.new('RGB', (800, 600), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)
    
    r1 = requests.post(
        f"{BASE_URL}/api/visual/detect-objects",
        files={'file': ('test.jpg', img_bytes, 'image/jpeg')}
    )
    
    if r1.status_code == 200:
        detect_data = r1.json()
        print(f"[OK] Detection: {detect_data['total_objects']} objects")
        
        # Use center of image as "detected object"
        bbox = [200, 150, 600, 450]
        
        # Step 2: Search with all Phase 3 & 4 features
        img_bytes.seek(0)
        r2 = requests.post(
            f"{BASE_URL}/api/visual/search-by-crop",
            files={'file': ('test.jpg', img_bytes, 'image/jpeg')},
            params={
                'x1': bbox[0], 'y1': bbox[1], 'x2': bbox[2], 'y2': bbox[3],
                'padding': 10,
                'top_k': 20,
                'min_similarity': 0.3,
                'use_cache': 'true',
                'enable_fallback': 'true',
                'min_results': 5,
                'detected_class': 'product'
            }
        )
        
        if r2.status_code == 200:
            search_data = r2.json()
            print(f"[OK] Search: {search_data['total_results']} results")
            print(f"[OK] Preprocessing: {search_data['model']['preprocessing']}")
            print(f"[OK] Cache: {search_data['performance']['was_cached']}")
            print(f"[OK] Fallback: {search_data['fallback']['fallback_used']}")
            
            # Verify all features present
            checks = [
                search_data.get('status') == 'success',
                'performance' in search_data,
                'cache_stats' in search_data,
                'fallback' in search_data,
                'model' in search_data,
                'filters' in search_data
            ]
            
            if all(checks):
                test_pass("phase4", "Full integration pipeline working")
            else:
                test_fail("phase4", "Integration pipeline incomplete")
        else:
            test_fail("phase4", f"Search failed: {r2.status_code}")
    else:
        test_fail("phase4", f"Detection failed: {r1.status_code}")
except Exception as e:
    test_fail("phase4", f"Integration error: {e}")

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("COMPREHENSIVE TEST SUMMARY")
print("=" * 80)

total_tests = sum([results[p]["tests"] for p in results])
total_passed = sum([results[p]["passed"] for p in results])
total_failed = sum([results[p]["failed"] for p in results])

for phase in ["phase1", "phase2", "phase3", "phase4"]:
    tests = results[phase]["tests"]
    passed = results[phase]["passed"]
    failed = results[phase]["failed"]
    rate = (passed / tests * 100) if tests > 0 else 0
    
    status = "[PASS]" if failed == 0 else "[FAIL]"
    print(f"\n{phase.upper()}: {status}")
    print(f"  Tests: {tests}")
    print(f"  Passed: {passed}")
    print(f"  Failed: {failed}")
    print(f"  Success Rate: {rate:.1f}%")

print("\n" + "=" * 80)
overall_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0
print(f"OVERALL: {total_passed}/{total_tests} tests passed ({overall_rate:.1f}%)")

if total_failed == 0:
    print("\n[SUCCESS] ALL PHASES VERIFIED - READY FOR PHASE 5")
else:
    print(f"\n[WARNING] {total_failed} TESTS FAILED - REVIEW BEFORE PHASE 5")

print("=" * 80)

# Exit with proper code
exit(0 if total_failed == 0 else 1)
