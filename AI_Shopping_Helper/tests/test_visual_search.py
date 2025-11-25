"""
Test script to verify Visual Search system is working
"""
import requests
import sys

API_URL = "http://localhost:5000"

def test_backend():
    """Test if backend is running"""
    print("🔧 Testing Backend...")
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Backend is running!")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Backend returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Backend is not running! Start it with: python app.py")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_visual_search_status():
    """Test visual search endpoint status"""
    print("\n🔍 Testing Visual Search Status...")
    try:
        response = requests.get(f"{API_URL}/api/visual/search_status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ Visual Search API is ready!")
            print(f"   Status: {data.get('status')}")
            print(f"   Model: {data.get('model')}")
            print(f"   Device: {data.get('device')}")
            
            artifacts = data.get('artifacts', {})
            if all(artifacts.values()):
                print("   ✅ All artifacts present")
                return True
            else:
                print("   ⚠️  Missing artifacts:")
                for name, present in artifacts.items():
                    if not present:
                        print(f"      - {name}")
                print("\n   Run this to build index:")
                print("   python -c \"from backend.ai.visual_search.pipeline import build_db_embeddings, build_faiss_index; build_db_embeddings(); build_faiss_index()\"")
                return False
        else:
            print(f"❌ Status check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_frontend():
    """Test if frontend is running"""
    print("\n🎨 Testing Frontend...")
    try:
        response = requests.get("http://localhost:3002", timeout=5)
        if response.status_code == 200:
            print("✅ Frontend is running!")
            print("   Access at: http://localhost:3002")
            print("   Visual Search: http://localhost:3002/visual-search")
            return True
        else:
            print(f"❌ Frontend returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Frontend is not running!")
        print("   Start it with: cd frontend-nextjs && npm run dev -- -p 3002")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    print("\n╔════════════════════════════════════════╗")
    print("║  HYPELENS AI - VISUAL SEARCH TEST     ║")
    print("╚════════════════════════════════════════╝\n")
    
    backend_ok = test_backend()
    visual_ok = test_visual_search_status() if backend_ok else False
    frontend_ok = test_frontend()
    
    print("\n" + "="*50)
    print("\n📊 Test Summary:")
    print(f"   Backend API:      {'✅ PASS' if backend_ok else '❌ FAIL'}")
    print(f"   Visual Search:    {'✅ PASS' if visual_ok else '❌ FAIL'}")
    print(f"   Frontend:         {'✅ PASS' if frontend_ok else '❌ FAIL'}")
    
    if all([backend_ok, visual_ok, frontend_ok]):
        print("\n🎉 All systems operational!")
        print("\n🚀 Ready to search!")
        print("   Visit: http://localhost:3002/visual-search")
        return 0
    else:
        print("\n⚠️  Some systems need attention")
        print("\n📝 Quick Start:")
        if not backend_ok:
            print("   1. Start backend: python app.py")
        if not visual_ok:
            print("   2. Build CLIP index (see instructions above)")
        if not frontend_ok:
            print("   3. Start frontend: cd frontend-nextjs && npm run dev -- -p 3002")
        return 1

if __name__ == "__main__":
    sys.exit(main())
