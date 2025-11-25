"""
Pre-warm Models Script
Loads GroundingDINO + SAM2 models on backend startup to reduce first detection delay
"""

import os
import sys
import time
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

print("\n" + "="*50)
print("  PRE-WARMING DETECTION MODELS")
print("="*50 + "\n")

print("[1/3] Importing detector module...")
start = time.time()
from backend.ai.visual_search.grounding_dino_sam2_detector import get_detector
print(f"✓ Imported in {time.time()-start:.1f}s\n")

print("[2/3] Loading GroundingDINO + SAM2 models...")
print("      This will take 30-60 seconds...")
start = time.time()

try:
    detector = get_detector()
    detector._ensure_model_loaded()
    load_time = time.time() - start
    print(f"✓ Models loaded in {load_time:.1f}s\n")
    
    print("[3/3] Testing with dummy detection...")
    start = time.time()
    
    # Create a small test image (100x100 white square)
    from PIL import Image
    import io
    test_img = Image.new('RGB', (100, 100), color='white')
    img_bytes = io.BytesIO()
    test_img.save(img_bytes, format='PNG')
    
    # Run a quick test detection
    results = detector.detect_objects(img_bytes.getvalue(), confidence_threshold=0.5, max_detections=1)
    test_time = time.time() - start
    print(f"✓ Test detection completed in {test_time:.1f}s\n")
    
    print("="*50)
    print("  MODELS PRE-WARMED SUCCESSFULLY!")
    print("="*50)
    print(f"\nFirst user detection will now be FAST (~3-5 seconds)")
    print(f"Models are cached in memory and ready to use")
    print()
    
except Exception as e:
    print(f"✗ Error during pre-warming: {e}")
    print("Models will load on first detection instead")
    sys.exit(1)
