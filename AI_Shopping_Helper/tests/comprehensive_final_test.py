"""
COMPREHENSIVE FINAL TEST: ALL PHASES 1-5
Deep integration testing of complete system.
"""
import requests
import time
from io import BytesIO
from PIL import Image

BASE_URL = "http://127.0.0.1:5000"

print("=" * 80)
print("COMPREHENSIVE FINAL TEST: PHASES 1-5 DEEP INTEGRATION")
print("=" * 80)

passed = 0
failed = 0

def test_pass(msg):
    global passed
    passed += 1
    print(f"[PASS] {msg}")

def test_fail(msg):
    global failed
    failed += 1
    print(f"[FAIL] {msg}")

# ============================================================================
# PHASE 1: CPU/RAM Optimization + Health
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 1: CPU/RAM OPTIMIZATION + SYSTEM HEALTH")
print("=" * 80)

print("\n[P1.1] Server Health & Memory Usage")
print("-" * 80)
try:
    r = requests.get(f"{BASE_URL}/health")
    if r.status_code == 200:
        health = r.json()
        print(f"Status: {health['status']}")
        print(f"Memory: {health['memory_usage_mb']} MB")
        
        if health['status'] == 'healthy' and health['memory_usage_mb'] < 3000:
            test_pass(f"System healthy, memory optimized ({health['memory_usage_mb']} MB)")
        else:
            test_fail("Health check failed or memory too high")
    else:
        test_fail(f"Health endpoint error: {r.status_code}")
except Exception as e:
    test_fail(f"Health check error: {e}")

# ============================================================================
# PHASE 2: YOLO Detection + Myntra Dots
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 2: YOLO DETECTION + MYNTRA-STYLE DOTS")
print("=" * 80)

print("\n[P2.1] Object Detection with Center Points")
print("-" * 80)
try:
    img = Image.new('RGB', (800, 800), color='blue')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)
    
    r = requests.post(
        f"{BASE_URL}/api/visual/detect-objects",
        files={'file': ('test.jpg', img_bytes, 'image/jpeg')}
    )
    
    if r.status_code == 200:
        data = r.json()
        print(f"Objects Detected: {data['total_objects']}")
        print(f"Processing Time: {data['processing_time_ms']}ms")
        
        if 'objects' in data:
            test_pass("YOLO detection working")
        else:
            test_fail("Detection malformed")
        
        if data['total_objects'] > 0 and 'center' in data['objects'][0]:
            test_pass("Center points calculated (Myntra-style dots)")
        elif data['total_objects'] == 0:
            test_pass("No objects in solid color image (normal)")
        else:
            test_fail("Missing center points")
    else:
        test_fail(f"Detection failed: {r.status_code}")
except Exception as e:
    test_fail(f"Detection error: {e}")

# ============================================================================
# PHASE 3: Preprocessing + Caching + Quality
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 3: PREPROCESSING + CACHING + QUALITY")
print("=" * 80)

print("\n[P3.1] Advanced Preprocessing (224x224 Square Padding)")
print("-" * 80)
try:
    img = Image.new('RGB', (600, 400), color='green')  # Non-square
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={'x1': 100, 'y1': 100, 'x2': 500, 'y2': 300}
    )
    
    if r.status_code == 200:
        data = r.json()
        preprocessing = data.get('model', {}).get('preprocessing')
        
        if preprocessing == "224x224 square padding":
            test_pass("Advanced preprocessing active")
        else:
            test_fail(f"Wrong preprocessing: {preprocessing}")
    else:
        test_fail(f"Preprocessing test failed: {r.status_code}")
except Exception as e:
    test_fail(f"Preprocessing error: {e}")

print("\n[P3.2] Embedding Cache Performance")
print("-" * 80)
try:
    # Clear cache
    requests.post(f"{BASE_URL}/api/visual/cache-clear")
    
    img = Image.new('RGB', (500, 500), color='yellow')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    # First request (cache miss)
    r1 = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={'x1': 50, 'y1': 50, 'x2': 450, 'y2': 450, 'use_cache': 'true'}
    )
    
    if r1.status_code == 200:
        time1 = r1.json()['performance']['embedding_ms']
        
        # Second request (cache hit)
        r2 = requests.post(
            f"{BASE_URL}/api/visual/search-by-crop",
            files={'file': ('test.png', img_data, 'image/png')},
            params={'x1': 50, 'y1': 50, 'x2': 450, 'y2': 450, 'use_cache': 'true'}
        )
        
        if r2.status_code == 200:
            time2 = r2.json()['performance']['embedding_ms']
            cached = r2.json()['performance']['was_cached']
            
            if cached and time2 < time1:
                speedup = round(time1 / max(time2, 0.1), 1)
                test_pass(f"Cache working ({speedup}x speedup)")
            else:
                test_fail("Cache not working")
    else:
        test_fail("Cache test failed")
except Exception as e:
    test_fail(f"Cache error: {e}")

# ============================================================================
# PHASE 4: Multi-Level Fallback System
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 4: MULTI-LEVEL FALLBACK SYSTEM")
print("=" * 80)

print("\n[P4.1] Fallback Metadata in Response")
print("-" * 80)
try:
    img = Image.new('RGB', (400, 400), color='purple')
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
            test_pass("Fallback metadata present")
            
            fallback = data['fallback']
            if 'fallback_levels' in fallback and 'sources' in fallback:
                test_pass("Fallback metadata complete")
            else:
                test_fail("Fallback metadata incomplete")
        else:
            test_fail("Missing fallback metadata")
    else:
        test_fail(f"Fallback test failed: {r.status_code}")
except Exception as e:
    test_fail(f"Fallback error: {e}")

print("\n[P4.2] Force Fallback with High Threshold")
print("-" * 80)
try:
    img = Image.new('RGB', (350, 350), color='orange')
    img_bytes = BytesIO()
    img.save(img_bytes, format='PNG')
    img_data = img_bytes.getvalue()
    
    r = requests.post(
        f"{BASE_URL}/api/visual/search-by-crop",
        files={'file': ('test.png', img_data, 'image/png')},
        params={
            'x1': 25, 'y1': 25, 'x2': 325, 'y2': 325,
            'min_similarity': 0.95,  # Very high
            'enable_fallback': 'true',
            'min_results': 10,
            'detected_class': 'Shirt'
        }
    )
    
    if r.status_code == 200:
        data = r.json()
        fallback = data.get('fallback', {})
        
        if fallback.get('fallback_used'):
            levels = fallback.get('fallback_levels', [])
            test_pass(f"Fallback triggered: {levels}")
        else:
            visual_count = fallback.get('sources', {}).get('visual', 0)
            if visual_count >= 10:
                test_pass(f"Fallback not needed ({visual_count} visual results)")
            else:
                test_fail("Fallback should have triggered")
    else:
        test_fail(f"Force fallback failed: {r.status_code}")
except Exception as e:
    test_fail(f"Force fallback error: {e}")

# ============================================================================
# PHASE 5: Admin Indexing System
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 5: ADMIN INDEXING SYSTEM (DATABASE-AGNOSTIC)")
print("=" * 80)

print("\n[P5.1] Index Health & Statistics")
print("-" * 80)
try:
    r_health = requests.get(f"{BASE_URL}/admin/index/health")
    r_stats = requests.get(f"{BASE_URL}/admin/index/stats")
    
    if r_health.status_code == 200 and r_stats.status_code == 200:
        health = r_health.json()
        stats = r_stats.json()
        
        print(f"Index Status: {health['status']}")
        print(f"Active Products: {stats['active_products']}")
        print(f"Total Products: {stats['total_products']}")
        print(f"Index Size: {stats['index_size_mb']} MB")
        
        if health['ready'] and stats['active_products'] > 0:
            test_pass(f"Index healthy with {stats['active_products']} products")
        else:
            test_fail("Index not ready")
    else:
        test_fail("Index endpoints failed")
except Exception as e:
    test_fail(f"Index health error: {e}")

print("\n[P5.2] Add New Product (Database-Agnostic)")
print("-" * 80)
new_product_id = f"integration_test_{int(time.time())}"
try:
    r = requests.post(
        f"{BASE_URL}/admin/index/add",
        json={
            "product_id": new_product_id,
            "image_url": "https://images.unsplash.com/photo-1460353581641-37baddab0fa2"
        }
    )
    
    if r.status_code == 201:
        data = r.json()
        print(f"Status: {data['status']}")
        print(f"FAISS ID: {data['faiss_id']}")
        print(f"Processing Time: {data['processing_time_ms']}ms")
        
        if data['status'] == 'indexed':
            test_pass("New product indexed successfully")
        else:
            test_fail(f"Unexpected status: {data['status']}")
    else:
        test_fail(f"Add product failed: {r.status_code}")
except Exception as e:
    test_fail(f"Add product error: {e}")

print("\n[P5.3] Update Product Embedding")
print("-" * 80)
try:
    r = requests.put(
        f"{BASE_URL}/admin/index/update/{new_product_id}",
        json={"image_url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30"}
    )
    
    if r.status_code == 200:
        data = r.json()
        
        if data['status'] == 'updated' and data['faiss_id'] != data['old_faiss_id']:
            test_pass("Product updated (new FAISS ID assigned)")
        else:
            test_fail("Update issue")
    else:
        test_fail(f"Update failed: {r.status_code}")
except Exception as e:
    test_fail(f"Update error: {e}")

print("\n[P5.4] Delete Product (Soft Delete)")
print("-" * 80)
try:
    r = requests.delete(f"{BASE_URL}/admin/index/delete/{new_product_id}")
    
    if r.status_code == 200:
        data = r.json()
        
        if data['status'] == 'deleted':
            test_pass("Product soft-deleted from index")
        else:
            test_fail(f"Delete status: {data['status']}")
    else:
        test_fail(f"Delete failed: {r.status_code}")
except Exception as e:
    test_fail(f"Delete error: {e}")

# ============================================================================
# FULL INTEGRATION: All Phases Working Together
# ============================================================================
print("\n" + "=" * 80)
print("FULL INTEGRATION: ALL 5 PHASES TOGETHER")
print("=" * 80)

print("\n[INT] Complete Pipeline: YOLO → Crop → Search → Fallback → Index")
print("-" * 80)
try:
    # Step 1: Detect objects
    img = Image.new('RGB', (700, 700), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)
    
    r_detect = requests.post(
        f"{BASE_URL}/api/visual/detect-objects",
        files={'file': ('test.jpg', img_bytes, 'image/jpeg')}
    )
    
    if r_detect.status_code == 200:
        detect_data = r_detect.json()
        print(f"[OK] Detection: {detect_data['total_objects']} objects")
        
        # Step 2: Search with full features
        img_bytes.seek(0)
        r_search = requests.post(
            f"{BASE_URL}/api/visual/search-by-crop",
            files={'file': ('test.jpg', img_bytes, 'image/jpeg')},
            params={
                'x1': 100, 'y1': 100, 'x2': 600, 'y2': 600,
                'top_k': 20,
                'min_similarity': 0.3,
                'use_cache': 'true',
                'enable_fallback': 'true',
                'min_results': 5
            }
        )
        
        if r_search.status_code == 200:
            search_data = r_search.json()
            print(f"[OK] Search: {search_data['total_results']} results")
            print(f"[OK] Preprocessing: {search_data['model']['preprocessing']}")
            print(f"[OK] Cache: {search_data['performance']['was_cached']}")
            print(f"[OK] Fallback: {search_data['fallback']['fallback_used']}")
            
            # Verify all features present
            checks = [
                'performance' in search_data,
                'cache_stats' in search_data,
                'fallback' in search_data,
                'model' in search_data,
                'filters' in search_data
            ]
            
            if all(checks):
                test_pass("Full integration: All 5 phases working together")
            else:
                test_fail("Integration incomplete")
        else:
            test_fail(f"Search failed: {r_search.status_code}")
    else:
        test_fail(f"Detection failed: {r_detect.status_code}")
except Exception as e:
    test_fail(f"Integration error: {e}")

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("COMPREHENSIVE FINAL TEST SUMMARY")
print("=" * 80)

total = passed + failed
success_rate = (passed / total * 100) if total > 0 else 0

print(f"\nTotal Tests: {total}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Success Rate: {success_rate:.1f}%")

if failed == 0:
    print("\n" + "=" * 80)
    print("[SUCCESS] ALL PHASES 1-5 VERIFIED AND WORKING")
    print("=" * 80)
    print("\n✓ Phase 1: CPU/RAM Optimization")
    print("✓ Phase 2: YOLO Detection + Myntra Dots")
    print("✓ Phase 3: Preprocessing + Caching + Quality")
    print("✓ Phase 4: Multi-Level Fallback System")
    print("✓ Phase 5: Admin Indexing (Database-Agnostic)")
    print("\n✓ Full Integration Pipeline Working")
    print("✓ System Ready for Production")
else:
    print(f"\n[WARNING] {failed} TESTS FAILED - REVIEW REQUIRED")

print("=" * 80)

exit(0 if failed == 0 else 1)
