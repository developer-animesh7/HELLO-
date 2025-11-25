"""
Download GroundingDINO + SAM2 models for Phase 6.

Run this script to download all required models:
    python download_phase6_models.py

Models downloaded:
1. Grounding DINO (330 MB) - Open-vocabulary detection
2. SAM2 (240 MB) - Pixel-perfect segmentation
"""

import os
import urllib.request
from pathlib import Path

# Create models directory
MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)

print("=" * 60)
print("PHASE 6: DOWNLOADING GROUNDINGDINO + SAM2 MODELS")
print("=" * 60)

# Model URLs
MODELS = [
    {
        "name": "Grounding DINO Config",
        "url": "https://raw.githubusercontent.com/IDEA-Research/GroundingDINO/main/groundingdino/config/GroundingDINO_SwinB_cfg.py",
        "path": MODELS_DIR / "groundingdino_swinb_cogcoor_config.py",
        "size": "~20 KB"
    },
    {
        "name": "Grounding DINO Checkpoint",
        "url": "https://huggingface.co/ShilongLiu/GroundingDINO/resolve/main/groundingdino_swinb_cogcoor.pth",
        "path": MODELS_DIR / "groundingdino_swinb_cogcoor.pth",
        "size": "~330 MB"
    },
    {
        "name": "SAM2 Config",
        "url": "https://raw.githubusercontent.com/facebookresearch/segment-anything-2/main/sam2_configs/sam2_hiera_b%2B.yaml",
        "path": MODELS_DIR / "sam2_hiera_base.yaml",
        "size": "~2 KB"
    },
    {
        "name": "SAM2 Checkpoint",
        "url": "https://dl.fbaipublicfiles.com/segment_anything_2/072824/sam2_hiera_base_plus.pt",
        "path": MODELS_DIR / "sam2_hiera_base.pt",
        "size": "~240 MB"
    }
]

def download_file(url, dest_path, desc):
    """Download file with progress."""
    if dest_path.exists():
        print(f"✓ {desc} already exists: {dest_path}")
        return
    
    print(f"\n📥 Downloading {desc}...")
    print(f"   URL: {url}")
    print(f"   Destination: {dest_path}")
    
    try:
        def report_progress(block_num, block_size, total_size):
            if total_size > 0:
                downloaded = block_num * block_size
                percent = min(100, downloaded * 100 / total_size)
                mb_downloaded = downloaded / (1024 * 1024)
                mb_total = total_size / (1024 * 1024)
                print(f"\r   Progress: {percent:.1f}% ({mb_downloaded:.1f}/{mb_total:.1f} MB)", end="")
        
        urllib.request.urlretrieve(url, dest_path, reporthook=report_progress)
        print(f"\n✅ Downloaded successfully!")
        
    except Exception as e:
        print(f"\n❌ Download failed: {e}")
        if dest_path.exists():
            dest_path.unlink()
        raise

# Download all models
print("\nStarting downloads...\n")

for model in MODELS:
    try:
        download_file(model["url"], model["path"], model["name"])
    except Exception as e:
        print(f"\n⚠️  Failed to download {model['name']}: {e}")
        print(f"   You can manually download from: {model['url']}")
        print(f"   Save to: {model['path']}\n")

print("\n" + "=" * 60)
print("DOWNLOAD COMPLETE!")
print("=" * 60)

# Verify all files
print("\nVerifying downloaded files:")
all_good = True
for model in MODELS:
    if model["path"].exists():
        size_mb = model["path"].stat().st_size / (1024 * 1024)
        print(f"✓ {model['name']}: {size_mb:.1f} MB")
    else:
        print(f"✗ {model['name']}: MISSING")
        all_good = False

if all_good:
    print("\n🎉 All models downloaded successfully!")
    print("\nNext steps:")
    print("1. Install dependencies: pip install groundingdino-py segment-anything-2 supervision")
    print("2. Run backend: python app.py")
    print("3. Test detection: Upload an image through the frontend")
else:
    print("\n⚠️  Some models are missing. Please download them manually.")

print("\n" + "=" * 60)
