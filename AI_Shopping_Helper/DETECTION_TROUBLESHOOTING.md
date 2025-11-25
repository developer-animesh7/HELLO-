# Detection Troubleshooting Guide

## ❌ Issue: "Failed to detect objects in the image"

### Root Causes & Solutions

---

## ✅ ISSUE #1: Backend Not Running

**Symptom:** Error message in browser console
**Cause:** Flask backend stopped or never started

**Solution:**
```powershell
# Check if backend is running
Get-Process python | Where-Object { $_.CommandLine -like "*app.py*" }

# If not running, start it:
cd "C:\AI Finder App SU\AI_Shopping_Helper"
.\venv\Scripts\Activate.ps1
python app.py
```

**Verify:** Open `http://127.0.0.1:5000/api/visual/yolo-status` in browser
- Should return JSON with model status

---

## ✅ ISSUE #2: Frontend Not Running

**Symptom:** Page won't load at localhost:3000
**Cause:** Next.js dev server stopped

**Solution:**
```powershell
# Check if frontend is running
Get-Process node | Where-Object { $_.CommandLine -like "*next*" }

# If not running, start it:
cd "C:\AI Finder App SU\AI_Shopping_Helper\frontend-nextjs"
npm run dev
```

**Verify:** Open `http://localhost:3000` in browser
- Should show the homepage

---

## ✅ ISSUE #3: Models Not Loaded Yet

**Symptom:** Detection fails immediately after backend starts
**Cause:** GroundingDINO + SAM2 models still loading (takes 30-60 seconds)

**Solution:**
- Wait 60 seconds after starting backend
- First detection will be slower (12-16 seconds)
- Subsequent detections faster (3-5 seconds)

**Verify:** Check backend terminal for:
```
INFO: GroundingDINO model loaded successfully
INFO: SAM2 predictor loaded successfully
```

---

## ✅ ISSUE #4: Image Type Not Supported

**Symptom:** Detection returns 0 objects
**Cause:** Image is screenshot, graphic, or text-heavy

**What Works:**
- ✅ Clear product photos
- ✅ Single product on plain background
- ✅ Good lighting
- ✅ Frontal view
- ✅ High resolution (1000+ pixels)

**What Doesn't Work:**
- ❌ Screenshots of e-commerce sites
- ❌ Graphics/illustrations
- ❌ Text-heavy images
- ❌ Very small products (<100px)
- ❌ Extremely cluttered backgrounds

**Solution:** Use actual product photography
- Download product image directly (right-click → Save Image)
- Don't screenshot the webpage

---

## ✅ ISSUE #5: Confidence Threshold Too High

**Symptom:** Objects visible but not detected
**Cause:** Default confidence 0.35 too strict

**Solution:** Already fixed - lowered to 0.25
- File: `backend/ai/visual_search/grounding_dino_sam2_detector.py`
- Line ~123: `DEFAULT_BOX_THRESHOLD = 0.25`

**Manual Override:**
```typescript
// In frontend API call
await detectObjects(imageFile, 0.15, 50)  // Lower confidence to 0.15
```

---

## ✅ ISSUE #6: Product Not in Vocabulary

**Symptom:** Similar products not detected
**Cause:** Product name not in 300+ category list

**Current Vocabulary Includes:**
- Electronics: smartphone, laptop, tablet, smartwatch, earbuds
- Fashion: shirt, jeans, shoes, saree, kurta
- Accessories: bag, watch, sunglasses, belt
- Traditional: ethnic wear, jewelry, handicrafts

**For Galaxy S23 specifically:**
- Detected as: "smartphone" or "mobile phone" ✅
- Not detected as: "samsung" or "galaxy" ❌

**Solution:** The vocabulary uses generic terms (smartphone) not brands
- This is intentional for broader compatibility
- Brand detection would require 1000+ additional categories

---

## ✅ ISSUE #7: CORS or Network Error

**Symptom:** Network error in browser console
**Cause:** Backend not accessible from frontend

**Check:**
```javascript
// In browser console (F12)
fetch('http://127.0.0.1:5000/api/visual/yolo-status')
  .then(r => r.json())
  .then(console.log)
```

**Solution:** Verify backend URL in `frontend-nextjs/src/lib/api.ts`:
```typescript
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:5000'
```

---

## ✅ ISSUE #8: Image Too Large

**Symptom:** 413 error
**Cause:** Image larger than 10MB

**Solution:**
```powershell
# Check image size
Get-Item "path\to\image.jpg" | Select-Object Length
```

If >10MB, resize before uploading:
- Recommended: 1500x1500 pixels max
- Format: JPG (smaller than PNG)

---

## 🧪 Testing Steps

### Step 1: Verify Servers Running
```powershell
# Check both processes
Get-Process python,node | Select-Object ProcessName,Id,@{N='Memory(MB)';E={[math]::Round($_.WorkingSet64/1MB,2)}}
```

### Step 2: Test Backend Directly
```powershell
# Using curl (if installed) or test in Postman
curl -X POST http://127.0.0.1:5000/api/visual/detect-objects `
  -F "file=@test_image.jpg" `
  -F "confidence=0.15"
```

### Step 3: Check Browser Console (F12)
Look for:
- Network errors (red in Network tab)
- API response codes (should be 200)
- Detection response (should have "objects" array)

### Step 4: Check Backend Logs
Backend terminal should show:
```
INFO: Detected X fashion items in Yms
```

If shows "Detected 0 fashion items" → Image issue (see #4)

---

## 🎯 Quick Fixes

### Fix #1: Restart Everything
```powershell
# Kill all processes
Get-Process python,node | Stop-Process -Force

# Wait 5 seconds
Start-Sleep 5

# Restart with startup script
.\start_full_system.ps1
```

### Fix #2: Lower Confidence in Frontend
Edit `frontend-nextjs/src/app/search/page.tsx`:
```typescript
// Line ~102
const response = await detectObjects(uploadedFile, 0.10, 25)  // Very low threshold
```

### Fix #3: Use Test Image
Try with known-good image:
```powershell
# Download test image
Invoke-WebRequest -Uri "https://m.media-amazon.com/images/I/71FOUsGU6WL._SX679_.jpg" -OutFile "test_phone.jpg"
```
Upload `test_phone.jpg` in browser

---

## 📊 Expected Results

### Samsung Galaxy S23 Image
**If it's a screenshot:** 0-2 objects (text, buttons detected as random items)
**If it's product photo:** 1-5 objects (smartphone, case, accessories)

### Fashion Product
**If clear photo:** 3-10 objects (shirt, pants, shoes, accessories)
**If catalog page:** 0-3 objects (too much clutter)

### Electronics Setup
**If well-lit photo:** 5-15 objects (laptop, mouse, keyboard, phone, etc.)
**If dark/blurry:** 0-2 objects

---

## 🔍 Debug Checklist

- [ ] Backend running (check process)
- [ ] Frontend running (check process)
- [ ] Waited 60 seconds after backend start
- [ ] Image is actual product photo (not screenshot)
- [ ] Image <10MB
- [ ] Browser console shows no CORS errors
- [ ] Backend logs show "model loaded"
- [ ] Using latest code (confidence lowered to 0.25)
- [ ] Tried with different image
- [ ] Tried with lower confidence (0.10)

---

## 💡 Pro Tips

### Best Detection Results
1. **Use actual product photos** (Amazon, Flipkart product images)
2. **Single product per image** (or few related items)
3. **Plain background** (white, gray, or simple)
4. **Good lighting** (bright, no shadows)
5. **Frontal view** (not angled or artistic)

### Download Product Images Properly
```
Right-click on product image → Save Image As
(Don't screenshot the webpage)
```

### Test with These URLs
- Amazon product image (direct link to image, not page)
- Flipkart product zoom image
- Your own product photos

---

## 🚨 Still Not Working?

### Check Backend Terminal Output
Look for these errors:

**"Model not found"**
- Run: `python download_phase6_models.py`
- Wait for 1.2GB download to complete

**"Out of memory"**
- Close other applications
- Requires 4GB+ RAM free

**"CUDA error"** or **"GPU"**
- Ignore, system uses CPU only
- Normal behavior

### Send Debug Info
If still failing, collect:
1. Backend terminal output (last 50 lines)
2. Browser console errors (F12 → Console tab)
3. Image you're trying to upload
4. System specs (RAM, CPU)

---

## ✅ Success Indicators

When working correctly:

```
Frontend Upload → "Detecting objects..." (3-16 sec)
                ↓
Backend Logs  → "INFO: Detected 7 fashion items in 5423ms"
                ↓
Frontend UI   → Shows interactive dots on detected objects
                ↓
Click Dot     → "AI Analyzing..." (100-300ms)
                ↓
Results       → Shows similar products with images & prices
```

**Memory Usage:** Backend should use ~2.8GB
**Detection Time:** 3-16 seconds
**Search Time:** 100-300ms
**Objects Found:** 1-20 per image (depends on image content)

---

## 📞 Common Questions

**Q: Why does it say "Failed to detect objects"?**
A: Usually backend not running or still loading models. Wait 60 seconds.

**Q: Why detected 0 objects on my Samsung photo?**
A: Likely a screenshot with text/graphics, not actual product photo.

**Q: Why is detection so slow?**
A: First detection loads models (12-16s). Subsequent runs faster (3-5s).

**Q: Can I detect brand names?**
A: No, vocabulary uses generic terms (smartphone, not Samsung Galaxy).

**Q: Why different results on same image?**
A: GroundingDINO is probabilistic. Lower confidence = more objects detected.

---

## 🎯 Bottom Line

**The system IS working correctly** if:
- Backend starts without errors
- Models load successfully (60 seconds)
- Test images detect objects
- Your specific image may just not be suitable

**Best image for testing:**
- Clear product photo
- Single item
- Plain background
- Good lighting
- 1000+ pixels

Try this test image first:
https://m.media-amazon.com/images/I/71FOUsGU6WL._SX679_.jpg

If that works → Your system is perfect, just need better source images!
