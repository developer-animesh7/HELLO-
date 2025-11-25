# Current Visual Search Workflow (UPGRADED)

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER UPLOADS IMAGE                           │
│                  (Frontend: Next.js 14)                         │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│               STEP 1: OBJECT DETECTION                          │
│  Tool: YOLOv8m-World (Medium, Open-Vocabulary)                  │
│  Settings: confidence=0.15, IOU=0.45                            │
│  Vocabulary: 170+ product classes (fashion, electronics, etc.)  │
│  Output: Bounding boxes + center points for detected items      │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│        STEP 2: DISPLAY DOTS (Myntra-Style UI)                   │
│  Frontend shows clickable dots at center points                 │
│  User taps a dot to select an item                              │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│         STEP 3: CROP SELECTED OBJECT                            │
│  Use bbox coordinates to crop image region                      │
│  Add 10px padding for context                                   │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│      STEP 4: GENERATE CLIP EMBEDDING                            │
│  Model: OpenCLIP ViT-L/14 (laion2b_s32b_b82k)                   │
│  Input: Cropped image (preprocessed)                            │
│  Output: 768-dimensional vector (normalized)                    │
│  CPU Optimization: 4 threads, FP32 precision                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│       STEP 5: FAISS L2 SIMILARITY SEARCH                        │
│  Index: IndexFlatL2 (Euclidean distance)                        │
│  Database: 20 product embeddings (768-dim)                      │
│  Output: Top-50 similar product IDs + L2 distances              │
│  Score: similarity = 1 / (1 + L2_distance)                      │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│      STEP 6: CATEGORY FILTER (Optional)                         │
│  Match product categories from products.json                    │
│  Categories: Shirt, TShirt, Smartphone, Laptop, Watch, Jewelry  │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│       STEP 7: RETURN RESULTS TO FRONTEND                        │
│  JSON Response:                                                 │
│    • product_ids: [108, 103, 102, ...]                          │
│    • similarity_scores: [0.89, 0.86, ...]                       │
│    • l2_distances: [0.12, 0.16, ...]                            │
│    • performance: {total_ms, embedding_ms, search_ms}           │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│           USER SEES PRODUCT RECOMMENDATIONS                     │
│              (Frontend renders results)                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## Technologies Used

### Backend (FastAPI - Port 5000)
- **YOLOv8m-World** - Open-vocabulary detection (55.9MB medium model, 170+ classes)
- **OpenCLIP ViT-L/14** - Image embeddings (768-dim, laion2b pretrained)
- **FAISS IndexFlatL2** - Vector similarity search (Euclidean distance)
- **PIL/Pillow** - Image processing
- **NumPy** - Array operations
- **Uvicorn** - ASGI server
- **PyTorch** - Deep learning framework (CPU optimized)

### Frontend (Next.js 14 - Port 3000)
- **React 18** - UI components
- **Framer Motion** - Animations
- **Axios** - HTTP client
- **EnhancedObjectSelector** - Dot-based UI component

### Data
- **products.json** - 20 products with metadata
- **image_embeds.npy** - Pre-computed CLIP embeddings (20x768)
- **id_map.npy** - Product ID mapping
- **index.faiss** - FAISS IndexFlatL2 file

---

## Key Configuration

| Setting | Value | Purpose |
|---------|-------|---------|
| Model | `yolov8m-world.pt` | Open-vocabulary detection |
| Vocabulary | 170+ classes | Fashion, electronics, home goods |
| Confidence | `0.15` | Low threshold for better coverage |
| IOU Threshold | `0.45` | Allow overlapping items |
| CLIP Model | `ViT-L/14` | High-accuracy embeddings |
| CLIP Pretrained | `laion2b_s32b_b82k` | Optimized for products |
| Embedding Dim | `768` | ViT-L/14 output size |
| FAISS Index | `IndexFlatL2` | Euclidean distance metric |
| Top-K Results | `50` | Optimized for CPU performance |
| CPU Threads | `4` | Prevent overheating on i5 |

---

## Endpoints

```
GET  /health                          → Server health check
GET  /api/visual/search_status        → CLIP model status (ViT-L/14)
GET  /api/visual/index-stats          → FAISS index statistics
GET  /api/visual/yolo-status          → YOLOv8m-World info + vocabulary
POST /api/visual/detect-objects       → Upload image → detect items (open-vocab)
POST /api/visual/visual-search        → Upload image/bbox → search products (L2 distance)
```

---

## Performance (i5 CPU)

- **Detection (YOLOv8m-World)**: ~2-4s (first run with model load)
- **Embedding (ViT-L/14)**: ~400-800ms
- **FAISS L2 Search**: ~20-40ms
- **Total Visual Search**: ~450-900ms
- **Memory**: ~1.2-1.5 GB (with models loaded)

---

## Vocabulary Sample (170+ Classes)

### Fashion
- Topwear: t-shirt, shirt, blouse, kurti, hoodie, jacket, blazer, sweater
- Bottomwear: jeans, pants, trousers, joggers, leggings, shorts, skirt
- Footwear: shoes, sneakers, boots, sandals, heels, sports shoes
- Accessories: watch, belt, sunglasses, cap, hat, scarf, jewelry

### Electronics
- Smartphones, tablets, laptops, smartwatch, earbuds, headphones
- Cameras, bluetooth speaker, power bank, charger

### Home & Kitchen
- Appliances: microwave, mixer grinder, air cooler, vacuum cleaner
- Utensils: pressure cooker, frying pan, water bottle, lunch box

[See full vocabulary in `yolo_world_detector.py`]

---

**Status**: ✅ All components upgraded and tested  
**Index**: Rebuilt with 768-dim embeddings (IndexFlatL2)  
**Last Updated**: 2025-11-19
