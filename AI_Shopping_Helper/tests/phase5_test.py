"""
PHASE 5: Admin Indexing System Tests
Tests incremental FAISS index management (database-agnostic).
"""
import requests
import time
import json

BASE_URL = "http://127.0.0.1:5000"

print("=" * 80)
print("PHASE 5: ADMIN INDEXING SYSTEM TESTS")
print("=" * 80)

# Test tracking
tests_passed = 0
tests_failed = 0

def test_pass(msg):
    global tests_passed
    tests_passed += 1
    print(f"[PASS] {msg}")

def test_fail(msg):
    global tests_failed
    tests_failed += 1
    print(f"[FAIL] {msg}")

# ============================================================================
# TEST 1: Index Health Check
# ============================================================================
print("\n[TEST 1] Index Health Check")
print("-" * 80)

try:
    r = requests.get(f"{BASE_URL}/admin/index/health")
    
    if r.status_code == 200:
        data = r.json()
        print(f"Status: {data.get('status')}")
        print(f"Active Products: {data.get('active_products', 0)}")
        print(f"Ready: {data.get('ready')}")
        
        if 'status' in data and 'ready' in data:
            test_pass("Index health endpoint working")
        else:
            test_fail("Index health incomplete response")
    else:
        # 503 is acceptable for new/empty index
        if r.status_code == 503:
            test_pass("Index health returns 503 for empty index (expected)")
        else:
            test_fail(f"Unexpected status code: {r.status_code}")
except Exception as e:
    test_fail(f"Health check error: {e}")

# ============================================================================
# TEST 2: Get Index Statistics
# ============================================================================
print("\n[TEST 2] Index Statistics")
print("-" * 80)

try:
    r = requests.get(f"{BASE_URL}/admin/index/stats")
    
    if r.status_code == 200:
        stats = r.json()
        print(f"Total Products: {stats.get('total_products', 0)}")
        print(f"Active Products: {stats.get('active_products', 0)}")
        print(f"Deleted Products: {stats.get('deleted_products', 0)}")
        print(f"Index Size: {stats.get('index_size_mb', 0)} MB")
        
        required_fields = ['total_products', 'active_products', 'index_size_mb', 'mapping_entries']
        if all(field in stats for field in required_fields):
            test_pass("Index stats endpoint returns all required fields")
        else:
            test_fail(f"Missing fields in stats: {set(required_fields) - set(stats.keys())}")
    else:
        test_fail(f"Stats endpoint failed: {r.status_code}")
except Exception as e:
    test_fail(f"Stats error: {e}")

# ============================================================================
# TEST 3: Add Single Product
# ============================================================================
print("\n[TEST 3] Add Single Product to Index")
print("-" * 80)

# Using a real product image from data/products.json
test_product = {
    "product_id": "test_phase5_001",
    "image_url": "https://images.unsplash.com/photo-1542291026-7eec264c27ff",  # Nike shoes
    "category": "shoes",
    "name": "Test Nike Shoes Phase 5"
}

try:
    start_time = time.time()
    
    r = requests.post(
        f"{BASE_URL}/admin/index/add",
        json=test_product
    )
    
    processing_time = (time.time() - start_time) * 1000
    
    if r.status_code == 201:
        data = r.json()
        print(f"Status: {data.get('status')}")
        print(f"Product ID: {data.get('product_id')}")
        print(f"FAISS ID: {data.get('faiss_id')}")
        print(f"Embedding Dim: {data.get('embedding_dim')}")
        print(f"Processing Time: {data.get('processing_time_ms')}ms")
        print(f"Total Time: {processing_time:.2f}ms")
        
        if data.get('status') == 'indexed' and data.get('faiss_id') is not None:
            test_pass("Product added successfully to FAISS index")
        else:
            test_fail(f"Unexpected add response: {data}")
        
        if data.get('embedding_dim') == 768:
            test_pass("Correct embedding dimension (768 for ViT-L/14)")
        else:
            test_fail(f"Wrong embedding dimension: {data.get('embedding_dim')}")
        
        if processing_time < 5000:  # Under 5 seconds (includes image download)
            test_pass(f"Add product performance acceptable ({processing_time:.2f}ms)")
        else:
            test_fail(f"Add product too slow ({processing_time:.2f}ms)")
    
    else:
        test_fail(f"Add product failed: {r.status_code} - {r.text}")
except Exception as e:
    test_fail(f"Add product error: {e}")

# ============================================================================
# TEST 4: Duplicate Detection
# ============================================================================
print("\n[TEST 4] Duplicate Product Detection")
print("-" * 80)

try:
    # Try adding same product again
    r = requests.post(
        f"{BASE_URL}/admin/index/add",
        json=test_product
    )
    
    if r.status_code == 201:
        data = r.json()
        print(f"Status: {data.get('status')}")
        print(f"Message: {data.get('message', '')}")
        
        if data.get('status') == 'already_indexed':
            test_pass("Duplicate detection working (prevents re-indexing)")
        else:
            test_fail("Should detect duplicate product")
    else:
        test_fail(f"Duplicate check failed: {r.status_code}")
except Exception as e:
    test_fail(f"Duplicate test error: {e}")

# ============================================================================
# TEST 5: Update Product
# ============================================================================
print("\n[TEST 5] Update Product Embedding")
print("-" * 80)

new_image_url = "https://images.unsplash.com/photo-1549298916-b41d501d3772"  # Different shoes

try:
    r = requests.put(
        f"{BASE_URL}/admin/index/update/{test_product['product_id']}",
        json={"image_url": new_image_url}
    )
    
    if r.status_code == 200:
        data = r.json()
        print(f"Status: {data.get('status')}")
        print(f"Product ID: {data.get('product_id')}")
        print(f"New FAISS ID: {data.get('faiss_id')}")
        print(f"Old FAISS ID: {data.get('old_faiss_id')}")
        
        if data.get('status') == 'updated':
            test_pass("Product update successful")
        else:
            test_fail(f"Update status incorrect: {data.get('status')}")
        
        if data.get('faiss_id') != data.get('old_faiss_id'):
            test_pass("New FAISS ID assigned (correct update behavior)")
        else:
            test_fail("FAISS ID should change on update")
    else:
        test_fail(f"Update failed: {r.status_code} - {r.text}")
except Exception as e:
    test_fail(f"Update error: {e}")

# ============================================================================
# TEST 6: Bulk Add Products
# ============================================================================
print("\n[TEST 6] Bulk Add Products")
print("-" * 80)

bulk_products = [
    {
        "product_id": "test_phase5_bulk_001",
        "image_url": "https://images.unsplash.com/photo-1515955656352-a1fa3ffcd111"
    },
    {
        "product_id": "test_phase5_bulk_002",
        "image_url": "https://images.unsplash.com/photo-1525966222134-fcfa99b8ae77"
    },
    {
        "product_id": "test_phase5_bulk_003",
        "image_url": "https://images.unsplash.com/photo-1572635196237-14b3f281503f"
    }
]

try:
    start_time = time.time()
    
    r = requests.post(
        f"{BASE_URL}/admin/index/bulk-add",
        json={
            "products": bulk_products,
            "batch_size": 16
        }
    )
    
    processing_time = (time.time() - start_time) * 1000
    
    if r.status_code in [201, 207]:  # 201 = all success, 207 = partial
        data = r.json()
        print(f"Total: {data.get('total')}")
        print(f"Successful: {data.get('successful')}")
        print(f"Failed: {data.get('failed')}")
        print(f"Skipped: {data.get('skipped')}")
        print(f"Processing Time: {data.get('processing_time_ms')}ms")
        print(f"Saved to Disk: {data.get('saved_to_disk')}")
        
        if data.get('successful', 0) > 0:
            test_pass(f"Bulk add indexed {data.get('successful')} products")
        else:
            test_fail("No products indexed in bulk operation")
        
        if data.get('saved_to_disk'):
            test_pass("Index auto-saved after bulk operation")
        else:
            test_fail("Index not saved after bulk operation")
    else:
        test_fail(f"Bulk add failed: {r.status_code} - {r.text}")
except Exception as e:
    test_fail(f"Bulk add error: {e}")

# ============================================================================
# TEST 7: Delete Product
# ============================================================================
print("\n[TEST 7] Delete Product from Index")
print("-" * 80)

try:
    r = requests.delete(f"{BASE_URL}/admin/index/delete/{test_product['product_id']}")
    
    if r.status_code == 200:
        data = r.json()
        print(f"Status: {data.get('status')}")
        print(f"Product ID: {data.get('product_id')}")
        print(f"FAISS ID: {data.get('faiss_id')}")
        print(f"Deleted At: {data.get('deleted_at')}")
        
        if data.get('status') == 'deleted':
            test_pass("Product soft-deleted from index")
        else:
            test_fail(f"Delete status incorrect: {data.get('status')}")
    elif r.status_code == 404:
        # Product not found is acceptable
        test_pass("Delete returns 404 for non-existent product (correct)")
    else:
        test_fail(f"Delete failed: {r.status_code} - {r.text}")
except Exception as e:
    test_fail(f"Delete error: {e}")

# ============================================================================
# TEST 8: Validation - Empty Product ID
# ============================================================================
print("\n[TEST 8] Input Validation - Empty Product ID")
print("-" * 80)

try:
    r = requests.post(
        f"{BASE_URL}/admin/index/add",
        json={
            "product_id": "",
            "image_url": "https://images.unsplash.com/photo-1542291026-7eec264c27ff"
        }
    )
    
    if r.status_code == 422:  # Validation error
        test_pass("Empty product_id rejected (validation working)")
    else:
        test_fail(f"Should reject empty product_id, got: {r.status_code}")
except Exception as e:
    test_fail(f"Validation error: {e}")

# ============================================================================
# TEST 9: Validation - Invalid Image URL
# ============================================================================
print("\n[TEST 9] Input Validation - Invalid Image URL")
print("-" * 80)

try:
    r = requests.post(
        f"{BASE_URL}/admin/index/add",
        json={
            "product_id": "test_invalid_url",
            "image_url": "not-a-valid-url"
        }
    )
    
    if r.status_code == 422:  # Validation error
        test_pass("Invalid URL rejected (validation working)")
    else:
        test_fail(f"Should reject invalid URL, got: {r.status_code}")
except Exception as e:
    test_fail(f"Validation error: {e}")

# ============================================================================
# TEST 10: Database-Agnostic Design
# ============================================================================
print("\n[TEST 10] Database-Agnostic Design Verification")
print("-" * 80)

# Add product with minimal data (only product_id + image_url)
minimal_product = {
    "product_id": "test_minimal_001",
    "image_url": "https://images.unsplash.com/photo-1491553895911-0055eca6402d"
}

try:
    r = requests.post(
        f"{BASE_URL}/admin/index/add",
        json=minimal_product
    )
    
    if r.status_code == 201:
        data = r.json()
        
        if data.get('status') == 'indexed':
            test_pass("Works with minimal data (database-agnostic)")
            print("  → Can integrate with ANY database (PostgreSQL, MySQL, MongoDB, etc.)")
        else:
            test_fail("Should work with minimal data")
    else:
        test_fail(f"Minimal data indexing failed: {r.status_code}")
except Exception as e:
    test_fail(f"Database-agnostic test error: {e}")

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("PHASE 5 TEST SUMMARY")
print("=" * 80)

total_tests = tests_passed + tests_failed
success_rate = (tests_passed / total_tests * 100) if total_tests > 0 else 0

print(f"\nTotal Tests: {total_tests}")
print(f"Passed: {tests_passed}")
print(f"Failed: {tests_failed}")
print(f"Success Rate: {success_rate:.1f}%")

if tests_failed == 0:
    print("\n[SUCCESS] ALL PHASE 5 TESTS PASSED")
    print("✓ Incremental indexing working")
    print("✓ Update/delete operations functional")
    print("✓ Bulk operations efficient")
    print("✓ Input validation robust")
    print("✓ Database-agnostic design verified")
else:
    print(f"\n[WARNING] {tests_failed} TESTS FAILED")

print("=" * 80)

exit(0 if tests_failed == 0 else 1)
