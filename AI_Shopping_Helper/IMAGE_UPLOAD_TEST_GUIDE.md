# Image Upload Testing Guide

## Quick Start (5 Minutes)

### Step 1: Start the System
```powershell
# In PowerShell
cd "C:\AI Finder App SU\AI_Shopping_Helper"
.\start_full_system.ps1
```

This will open 2 new windows:
- **Backend:** Python Flask server on port 5000
- **Frontend:** Next.js dev server on port 3000

Wait 30-60 seconds for initialization.

---

## Step 2: Open Visual Search Page

Open your browser and navigate to:
```
http://localhost:3000/search?mode=image
```

You should see:
- ✅ Upload interface with drag & drop zone
- ✅ "Upload Product Image" heading
- ✅ File format info (PNG, JPG, JPEG, GIF, WEBP)

---

## Step 3: Upload Test Image

### Option A: Drag & Drop
1. Find an image on your computer (fashion, electronics, etc.)
2. Drag it into the upload zone
3. Watch automatic object detection start

### Option B: Click to Browse
1. Click anywhere in the upload zone
2. Select an image from your files
3. Watch automatic object detection start

---

## Step 4: What Happens Next?

### Automatic Object Detection (3-16 seconds)
```
"Detecting objects..."
```
The system uses **GroundingDINO + SAM2** with **300+ categories** to find:
- Fashion items (saree, kurta, shirt, shoes, jewelry)
- Electronics (smartphone, laptop, earbuds, smartwatch)
- Accessories (bag, watch, sunglasses, belt)
- Traditional items (ethnic wear, handicrafts)

### Interactive Object Selector Opens
- ✅ Detected objects shown with clickable dots
- ✅ Each dot represents a found product
- ✅ Hover to see object name and confidence
- ✅ Click any dot to search similar products

---

## Step 5: Search Similar Products

1. **Click on a detected object** (e.g., "saree" at 85% confidence)
2. Watch visual search run (100-300ms)
3. See similar products from database
4. Each result shows:
   - Product image
   - Product name
   - Price and currency
   - Rating (if available)
   - "View Product" button

---

## Testing Different Images

### Indian Fashion
- **Saree:** Detects saree, blouse, jewelry
- **Salwar Kameez:** Detects kurta, dupatta, accessories
- **Lehenga:** Detects lehenga, choli, jewelry, footwear

### Electronics
- **Smartphone Setup:** Detects phone, earbuds, smartwatch, charger
- **Laptop Desk:** Detects laptop, mouse, keyboard, headphones
- **Camera Gear:** Detects camera, lens, bag, accessories

### Mixed Products
- **Fashion Flatlay:** Detects multiple accessories, clothing, jewelry
- **Shopping Haul:** Detects various products in one image
- **Product Catalog:** Detects all visible items

---

## Expected Performance

### First Upload
- **Detection:** 12-16 seconds (model loading)
- **Search:** 200-300ms
- **Memory:** ~2.8GB

### Subsequent Uploads
- **Detection:** 3-5 seconds (cached models)
- **Search:** 100-200ms
- **Memory:** Stable at 2.8GB

---

## Troubleshooting

### No Objects Detected
**Cause:** Low confidence or unclear image
**Solution:**
- Try higher resolution image
- Ensure good lighting
- Upload closer product shots
- Still works - manual crop available

### Backend Not Running
**Error:** "Failed to detect objects in the image"
**Solution:**
```powershell
# Check backend status
Get-Process python | Where-Object { $_.CommandLine -like "*app.py*" }

# Restart if needed
cd "C:\AI Finder App SU\AI_Shopping_Helper"
.\venv\Scripts\Activate.ps1
python app.py
```

### Frontend Not Loading
**Error:** Page won't load at localhost:3000
**Solution:**
```powershell
# Check frontend status
Get-Process node | Where-Object { $_.CommandLine -like "*next-server*" }

# Restart if needed
cd "C:\AI Finder App SU\AI_Shopping_Helper\frontend-nextjs"
npm run dev
```

### Slow First Detection
**Normal Behavior:**
- First detection: 12-16 seconds (model loading)
- Models: GroundingDINO (894MB) + SAM2 (309MB)
- Subsequent: 3-5 seconds (cached)

---

## API Endpoints Being Used

### 1. Object Detection
```
POST http://127.0.0.1:5000/api/visual/detect-objects
- Detects objects using GroundingDINO + SAM2
- Returns bounding boxes and center points
- 300+ category vocabulary
```

### 2. Visual Search
```
POST http://127.0.0.1:5000/api/visual/visual-search
- Searches using CLIP embeddings
- Uses bounding box from selected object
- Returns similar product IDs
```

### 3. Get Products
```
POST http://127.0.0.1:5000/api/products/batch
- Fetches full product details
- Converts IDs to displayable products
```

---

## Advanced Features

### Category Hint (Optional)
1. Click "Add category hint"
2. Select from dropdown (Smartphone, Saree, etc.)
3. Helps narrow search results
4. Improves accuracy for specific categories

### Manual Search
- If auto-detect fails, click "Find Similar Products"
- Searches entire uploaded image
- Uses global category hint if provided

### Multiple Objects
- System detects up to 50 objects per image
- Each clickable independently
- Compare different detected items

---

## Sample Images to Test

### Download Test Images
1. Google Images: "indian saree product"
2. Google Images: "smartphone with accessories"
3. Google Images: "fashion flatlay"
4. Your own product photos

### Best Results With
- ✅ Clear product photos
- ✅ Good lighting
- ✅ Single or few products
- ✅ Frontal view
- ✅ High resolution (1000+ pixels)

---

## System Specifications

### Vocabulary Coverage
- **Total Categories:** 300+
- **Fashion:** 70+ (traditional + western)
- **Electronics:** 25+
- **Home & Kitchen:** 25+
- **Beauty:** 15+
- **Sports:** 10+
- **Traditional Indian:** 10+

### Models Used
- **GroundingDINO:** Open-vocabulary object detection
- **SAM2:** Pixel-accurate segmentation
- **CLIP:** Visual similarity search
- **FAISS:** Fast similarity matching

### CPU Optimization
- **Threads:** 2 (Phase 1 compliant)
- **Memory:** <3GB per model
- **Device:** CPU only (no GPU needed)
- **Target:** Intel i5 processors

---

## Success Indicators

✅ **Image uploads successfully**
✅ **Object detection completes in 3-16 seconds**
✅ **Interactive dots appear on detected objects**
✅ **Clicking dot triggers visual search**
✅ **Similar products display with images and prices**
✅ **Performance metrics show sub-second search times**

---

## What to Observe

### Console Logs (Browser F12)
- API calls to backend
- Detection responses
- Search results
- Error messages

### Network Tab (Browser F12)
- `/detect-objects` - Should return 200 OK
- `/visual-search` - Should return 200 OK
- `/products/batch` - Should return product data

### Backend Terminal
- Model loading messages
- Detection processing logs
- Search queries
- Performance metrics

---

## Need Help?

### Check Logs
```powershell
# Backend logs in first terminal window
# Frontend logs in second terminal window
```

### Verify Services
```powershell
# Backend should show:
# * Running on http://127.0.0.1:5000

# Frontend should show:
# - Local: http://localhost:3000
```

### Test Backend Directly
```powershell
# Open browser
http://127.0.0.1:5000/api/visual/yolo-status

# Should return model status JSON
```

---

## Ready to Test! 🚀

Your system is now configured with:
- ✅ 300+ Indian e-commerce product categories
- ✅ Frontend connected to backend
- ✅ Visual upload interface
- ✅ Automatic object detection
- ✅ Interactive search
- ✅ CPU-optimized performance

**Start testing by running:** `.\start_full_system.ps1`
