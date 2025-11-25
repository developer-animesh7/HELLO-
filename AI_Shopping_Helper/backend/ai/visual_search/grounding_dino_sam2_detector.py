"""
Grounding DINO + SAM2 Detector for Fashion Items
Phase 6: Production-ready replacement for YOLO-World

Optimized for:
- CPU inference (i5 13th Gen + 16GB RAM)
- Phase 1 compliance (2 threads, singleton pattern, <3GB RAM)
- Open-vocabulary fashion detection
- Pixel-perfect segmentation
- Memory-efficient processing
"""

from __future__ import annotations
import os
import gc
import logging
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from io import BytesIO
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F

# Phase 1: CPU Optimization
torch.set_num_threads(2)
torch.set_num_interop_threads(1)

logger = logging.getLogger(__name__)

# Configuration
MODEL_DIR = os.path.join("models")
DINO_CONFIG = os.path.join(MODEL_DIR, "groundingdino_swinb_cogcoor_config.py")
DINO_CHECKPOINT = os.path.join(MODEL_DIR, "groundingdino_swinb_cogcoor.pth")
SAM2_CONFIG = os.path.join(MODEL_DIR, "sam2_hiera_base.yaml")
SAM2_CHECKPOINT = os.path.join(MODEL_DIR, "sam2_hiera_base.pt")

# Indian E-commerce Product Vocabulary (150+ categories)
# Covers Fashion, Electronics, Home, Beauty, Sports, and Traditional Indian items
FASHION_PROMPT = (
    # Men's Fashion
    "shirt . t-shirt . polo shirt . formal shirt . casual shirt . kurta . sherwani . "
    "pants . jeans . trousers . chinos . cargo pants . shorts . dhoti . pajama . "
    "blazer . suit . waistcoat . jacket . leather jacket . denim jacket . bomber jacket . "
    "sweater . hoodie . sweatshirt . cardigan . pullover . "
    
    # Women's Fashion
    "saree . sari . lehenga . salwar kameez . kurti . kurta . anarkali . "
    "dress . gown . maxi dress . midi dress . mini dress . "
    "top . blouse . tunic . crop top . tank top . camisole . "
    "skirt . palazzo . leggings . jeggings . capri . "
    "dupatta . stole . shawl . chunni . "
    
    # Footwear
    "shoes . sneakers . running shoes . sports shoes . casual shoes . formal shoes . "
    "sandals . flip-flops . slippers . kolhapuri . mojari . jutti . "
    "boots . ankle boots . knee boots . chelsea boots . "
    "heels . high heels . wedges . stilettos . pumps . "
    
    # Accessories
    "watch . wristwatch . smartwatch . fitness band . "
    "sunglasses . eyeglasses . spectacles . reading glasses . "
    "bag . handbag . purse . wallet . clutch . sling bag . tote bag . "
    "backpack . laptop bag . school bag . travel bag . duffel bag . "
    "belt . leather belt . canvas belt . "
    "scarf . muffler . bandana . headband . "
    "tie . bow tie . cufflinks . suspenders . "
    
    # Jewelry
    "necklace . chain . pendant . choker . "
    "earrings . studs . hoops . jhumka . chandbali . "
    "ring . finger ring . toe ring . "
    "bracelet . bangle . kada . mangalsutra . "
    "anklet . payal . nose ring . nath . maang tikka . "
    
    # Electronics
    "smartphone . mobile phone . iphone . android phone . "
    "laptop . notebook . macbook . chromebook . gaming laptop . "
    "tablet . ipad . android tablet . "
    "headphones . earphones . earbuds . airpods . wireless earbuds . "
    "speaker . bluetooth speaker . smart speaker . soundbar . "
    "camera . dslr . mirrorless camera . action camera . webcam . "
    "television . tv . smart tv . led tv . "
    "mouse . keyboard . gaming mouse . wireless mouse . "
    "charger . power bank . usb cable . adapter . "
    "hard drive . ssd . pendrive . memory card . "
    
    # Home & Kitchen
    "mixer . grinder . juicer . blender . "
    "microwave . oven . toaster . air fryer . "
    "refrigerator . fridge . washing machine . "
    "iron . steam iron . vacuum cleaner . "
    "fan . ceiling fan . table fan . air cooler . "
    "kettle . electric kettle . water purifier . "
    "cookware . pan . pot . kadai . tawa . pressure cooker . "
    "dinner set . plate . bowl . glass . cup . mug . "
    "bedsheet . pillow . cushion . blanket . quilt . comforter . "
    "curtain . carpet . rug . doormat . "
    
    # Beauty & Personal Care
    "perfume . fragrance . deodorant . body spray . "
    "lipstick . lip gloss . lip balm . kajal . eyeliner . mascara . "
    "foundation . compact . powder . blush . highlighter . "
    "shampoo . conditioner . hair oil . hair serum . "
    "face wash . face cream . moisturizer . sunscreen . "
    "body lotion . body wash . soap . "
    "trimmer . shaver . razor . hair dryer . straightener . "
    
    # Sports & Fitness
    "gym bag . sports bag . yoga mat . dumbbells . resistance band . "
    "cricket bat . cricket ball . football . basketball . volleyball . "
    "badminton racket . tennis racket . shuttle cock . "
    "cycling gloves . knee pad . elbow pad . helmet . "
    "running shoes . sports shoes . track pants . gym wear . "
    
    # Kids & Baby
    "toy . soft toy . doll . action figure . puzzle . "
    "baby clothes . romper . onesie . "
    "school bag . water bottle . lunch box . pencil box . "
    "diaper . baby wipes . feeding bottle . "
    
    # Books & Stationery
    "book . notebook . diary . planner . "
    "pen . pencil . eraser . sharpener . "
    "backpack . pencil case . "
    
    # Traditional & Ethnic
    "pooja items . diya . incense sticks . agarbatti . "
    "traditional wear . ethnic wear . festive wear . "
    "handicraft . decorative items . wall hanging . "
    "artificial jewelry . imitation jewelry . fashion jewelry"
)

# Detection thresholds (lowered for better coverage on product images)
DEFAULT_BOX_THRESHOLD = float(os.getenv("DINO_BOX_THRESHOLD", "0.25"))  # Lowered from 0.35
DEFAULT_TEXT_THRESHOLD = float(os.getenv("DINO_TEXT_THRESHOLD", "0.20"))  # Lowered from 0.25
MAX_IMAGE_SIZE = int(os.getenv("DINO_MAX_IMAGE_SIZE", "800"))  # Reduced from 1280 for faster processing

# Global model cache (singleton pattern)
_dino_model = None
_sam2_predictor = None
_model_lock = False


class GroundingDINOSAM2Detector:
    """
    Singleton detector for fashion items using Grounding DINO + SAM2.
    
    Phase 1 Compliant:
    - Singleton pattern for memory efficiency
    - 2 CPU threads maximum
    - Lazy loading (models load on first use)
    - Automatic garbage collection
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.dino_config = DINO_CONFIG
        self.dino_checkpoint = DINO_CHECKPOINT
        self.sam2_config = SAM2_CONFIG
        self.sam2_checkpoint = SAM2_CHECKPOINT
        
        self.text_prompt = FASHION_PROMPT
        self.box_threshold = DEFAULT_BOX_THRESHOLD
        self.text_threshold = DEFAULT_TEXT_THRESHOLD
        
        self._initialized = True
        logger.info("✅ GroundingDINOSAM2Detector initialized (models will load on first use)")
    
    def _load_models(self):
        """Lazy load models on first detection (Phase 1: memory optimization)"""
        global _dino_model, _sam2_predictor, _model_lock
        
        if _dino_model is not None and _sam2_predictor is not None:
            return  # Already loaded
        
        # Thread safety
        if _model_lock:
            import time
            for _ in range(100):  # Wait up to 10 seconds
                time.sleep(0.1)
                if _dino_model is not None and _sam2_predictor is not None:
                    return
            raise RuntimeError("Model loading timeout")
        
        try:
            _model_lock = True
            
            # Load Grounding DINO
            if _dino_model is None:
                logger.info(f"Loading Grounding DINO from {self.dino_checkpoint}")
                
                # Import here to avoid loading if not needed
                from groundingdino.util.inference import load_model
                
                _dino_model = load_model(
                    model_config_path=self.dino_config,
                    model_checkpoint_path=self.dino_checkpoint,
                    device="cpu"
                )
                
                # Phase 1: Set to eval mode, disable gradients
                _dino_model.eval()
                for param in _dino_model.parameters():
                    param.requires_grad = False
                
                logger.info("✅ Grounding DINO loaded successfully")
            
            # Load SAM2
            if _sam2_predictor is None:
                logger.info(f"Loading SAM2 from pretrained model")
                
                # Import here to avoid loading if not needed
                from sam2.sam2_image_predictor import SAM2ImagePredictor
                
                # Use the from_pretrained class method (easier than build_sam2 + Hydra)
                _sam2_predictor = SAM2ImagePredictor.from_pretrained(
                    "facebook/sam2-hiera-base-plus",
                    device="cpu"
                )
                logger.info("✅ SAM2 loaded successfully")
            
            # Phase 1: Memory cleanup
            gc.collect()
            
        except Exception as e:
            logger.error(f"Failed to load models: {e}", exc_info=True)
            _dino_model = None
            _sam2_predictor = None
            raise RuntimeError(f"Model loading failed: {str(e)}")
        
        finally:
            _model_lock = False
    
    def detect_objects(
        self,
        image_bytes: bytes,
        confidence_threshold: Optional[float] = None,
        max_detections: int = 50,
        custom_prompt: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Detect fashion items in image using Grounding DINO + SAM2.
        
        Args:
            image_bytes: Image as bytes
            confidence_threshold: Minimum box confidence (default: 0.35)
            max_detections: Maximum objects to detect (default: 50)
            custom_prompt: Custom text prompt (default: FASHION_PROMPT)
        
        Returns:
            List of detections with bbox, center, class, confidence, mask
            
        Raises:
            ValueError: Invalid input
            RuntimeError: Detection failed
        """
        if not image_bytes or len(image_bytes) == 0:
            raise ValueError("Empty image provided")
        
        box_threshold = confidence_threshold if confidence_threshold is not None else self.box_threshold
        
        if not 0.0 <= box_threshold <= 1.0:
            raise ValueError(f"Confidence threshold must be 0-1, got {box_threshold}")
        
        try:
            # Load models (lazy)
            self._load_models()
            
            # Load image
            try:
                image = Image.open(BytesIO(image_bytes)).convert("RGB")
            except Exception as img_err:
                logger.error(f"Failed to open image: {img_err}")
                raise ValueError(f"Invalid image file: {str(img_err)}")
            
            original_size = image.size
            
            # Resize if too large (Phase 1: memory optimization)
            if max(image.size) > MAX_IMAGE_SIZE:
                scale = MAX_IMAGE_SIZE / max(image.size)
                new_size = (int(image.size[0] * scale), int(image.size[1] * scale))
                image = image.resize(new_size, Image.Resampling.LANCZOS)
                logger.debug(f"Resized image from {original_size} to {new_size}")
            
            image_np = np.array(image)
            
            # STEP 1: Grounding DINO Detection
            logger.debug("Running Grounding DINO detection...")
            
            prompt = custom_prompt or self.text_prompt
            
            with torch.no_grad():
                boxes, logits, phrases = self._predict_dino(
                    image_np,
                    text_prompt=prompt,
                    box_threshold=box_threshold,
                    text_threshold=self.text_threshold
                )
            
            if len(boxes) == 0:
                logger.warning(f"No objects detected with threshold {box_threshold}")
                # Return empty list (fallback will handle in pipeline)
                return []
            
            logger.info(f"Grounding DINO detected {len(boxes)} objects")
            
            # STEP 2: SAM2 Segmentation
            logger.debug("Running SAM2 segmentation...")
            
            _sam2_predictor.set_image(image_np)
            
            results = []
            scale_x = original_size[0] / image.size[0] if image.size[0] != original_size[0] else 1.0
            scale_y = original_size[1] / image.size[1] if image.size[1] != original_size[1] else 1.0
            
            for i, (box, logit, phrase) in enumerate(zip(boxes, logits, phrases)):
                if i >= max_detections:
                    break
                
                try:
                    # Convert normalized box to pixel coordinates
                    h, w = image_np.shape[:2]
                    x_center, y_center, box_w, box_h = box
                    x1 = int((x_center - box_w / 2) * w)
                    y1 = int((y_center - box_h / 2) * h)
                    x2 = int((x_center + box_w / 2) * w)
                    y2 = int((y_center + box_h / 2) * h)
                    
                    # Clamp to image bounds
                    x1 = max(0, min(x1, w))
                    y1 = max(0, min(y1, h))
                    x2 = max(0, min(x2, w))
                    y2 = max(0, min(y2, h))
                    
                    # SAM2 segmentation using box prompt
                    with torch.no_grad():
                        masks, iou_predictions, _ = _sam2_predictor.predict(
                            box=np.array([x1, y1, x2, y2]),
                            multimask_output=False
                        )
                    
                    mask = masks[0]  # Best mask
                    
                    # Scale back to original image size
                    x1_orig = int(x1 * scale_x)
                    y1_orig = int(y1 * scale_y)
                    x2_orig = int(x2 * scale_x)
                    y2_orig = int(y2 * scale_y)
                    
                    # Calculate center for Myntra-style dot
                    center_x = int((x1_orig + x2_orig) / 2)
                    center_y = int((y1_orig + y2_orig) / 2)
                    
                    # Calculate area
                    area = int(np.sum(mask))
                    
                    results.append({
                        "id": i,
                        "bbox": [x1_orig, y1_orig, x2_orig, y2_orig],
                        "center": [center_x, center_y],
                        "class": phrase.strip(),
                        "class_id": i,  # No fixed class IDs (open vocabulary)
                        "confidence": round(float(logit), 4),
                        "area": area,
                        "mask": mask.tolist() if area > 0 else None  # For precise cropping
                    })
                
                except Exception as box_err:
                    logger.warning(f"Failed to process detection {i}: {box_err}")
                    continue
            
            # Sort by confidence (highest first)
            results.sort(key=lambda x: x["confidence"], reverse=True)
            
            # Remove area field (internal only)
            for obj in results:
                obj.pop("area", None)
            
            logger.info(f"✓ Successfully processed {len(results)} detections")
            
            # Phase 1: Cleanup
            del image
            del image_np
            gc.collect()
            
            return results
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Detection failed: {e}", exc_info=True)
            raise RuntimeError(f"Detection failed: {str(e)}")
    
    def _predict_dino(
        self,
        image: np.ndarray,
        text_prompt: str,
        box_threshold: float,
        text_threshold: float
    ) -> Tuple[torch.Tensor, torch.Tensor, List[str]]:
        """
        Run Grounding DINO prediction.
        
        Returns:
            boxes: Normalized [cx, cy, w, h] format
            logits: Confidence scores
            phrases: Detected class labels
        """
        from groundingdino.util.inference import predict
        from groundingdino.util import box_ops
        import torchvision.transforms as T
        
        # Convert numpy array to torch tensor
        # GroundingDINO expects tensor in (C, H, W) format, normalized to [0, 1]
        transform = T.Compose([
            T.ToTensor(),  # Converts HWC numpy to CHW tensor and scales to [0,1]
        ])
        
        image_tensor = transform(image)
        
        boxes, logits, phrases = predict(
            model=_dino_model,
            image=image_tensor,
            caption=text_prompt,
            box_threshold=box_threshold,
            text_threshold=text_threshold,
            device="cpu"
        )
        
        return boxes, logits, phrases
    
    def crop_with_mask(
        self,
        image_bytes: bytes,
        mask: np.ndarray,
        bbox: List[int]
    ) -> bytes:
        """
        Crop image using SAM2 segmentation mask for clean object extraction.
        
        Args:
            image_bytes: Original image
            mask: Binary segmentation mask from SAM2
            bbox: Bounding box [x1, y1, x2, y2] for cropping region
        
        Returns:
            Cropped image as JPEG bytes
        """
        try:
            image = Image.open(BytesIO(image_bytes)).convert("RGB")
            image_np = np.array(image)
            
            # Apply mask
            if mask.shape[:2] != image_np.shape[:2]:
                # Resize mask to match image
                from skimage.transform import resize
                mask = resize(mask, image_np.shape[:2], order=0, preserve_range=True).astype(bool)
            
            # Mask out background
            masked_image = image_np.copy()
            masked_image[~mask] = 255  # White background
            
            # Crop to bbox
            x1, y1, x2, y2 = bbox
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(image.width, x2)
            y2 = min(image.height, y2)
            
            cropped = masked_image[y1:y2, x1:x2]
            
            # Convert to PIL and save
            cropped_pil = Image.fromarray(cropped.astype(np.uint8))
            
            output = BytesIO()
            cropped_pil.save(output, format="JPEG", quality=92, optimize=True)
            
            return output.getvalue()
        
        except Exception as e:
            logger.error(f"Mask cropping failed: {e}")
            # Fallback to regular crop
            return crop_object(image_bytes, bbox, padding=10)


def crop_object(image_bytes: bytes, bbox: List[int], padding: int = 10) -> bytes:
    """
    Crop object from image using bounding box (same API as YOLO detector).
    
    Args:
        image_bytes: Original image as bytes
        bbox: Bounding box [x1, y1, x2, y2]
        padding: Extra pixels around bbox
    
    Returns:
        Cropped image as JPEG bytes
    """
    if not image_bytes:
        raise ValueError("Empty image provided")
    
    if len(bbox) != 4:
        raise ValueError(f"bbox must have 4 values, got {len(bbox)}")
    
    try:
        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        
        x1, y1, x2, y2 = bbox
        
        # Add padding
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(image.width, x2 + padding)
        y2 = min(image.height, y2 + padding)
        
        if x1 >= x2 or y1 >= y2:
            raise ValueError(f"Invalid bbox coordinates: [{x1}, {y1}, {x2}, {y2}]")
        
        cropped = image.crop((x1, y1, x2, y2))
        
        if cropped.width < 10 or cropped.height < 10:
            raise ValueError(f"Cropped region too small: {cropped.size}")
        
        output = BytesIO()
        cropped.save(output, format="JPEG", quality=92, optimize=True)
        
        return output.getvalue()
    
    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Image cropping failed: {e}")
        raise RuntimeError(f"Image cropping failed: {str(e)}")


def detect_objects(
    image_bytes: bytes,
    confidence_threshold: float = DEFAULT_BOX_THRESHOLD,
    max_detections: int = 50
) -> List[Dict[str, Any]]:
    """
    Main detection function (same API as YOLO detector for drop-in replacement).
    
    Args:
        image_bytes: Image as bytes
        confidence_threshold: Minimum confidence (0.0-1.0)
        max_detections: Max objects to return
    
    Returns:
        List of detected objects with bbox, center, class, confidence
    """
    detector = get_detector()
    return detector.detect_objects(
        image_bytes=image_bytes,
        confidence_threshold=confidence_threshold,
        max_detections=max_detections
    )


def get_detector() -> GroundingDINOSAM2Detector:
    """Get singleton detector instance"""
    return GroundingDINOSAM2Detector()


def get_dino_sam2_stats() -> Dict[str, Any]:
    """Get detector statistics and configuration"""
    detector = get_detector()
    
    return {
        "detector": "GroundingDINO + SAM2",
        "dino_model": "SwinB-CoCo",
        "sam2_model": "Hiera Base+",
        "device": "CPU",
        "box_threshold": detector.box_threshold,
        "text_threshold": detector.text_threshold,
        "max_image_size": MAX_IMAGE_SIZE,
        "fashion_classes": len([c for c in FASHION_PROMPT.split('.') if c.strip()]),
        "is_loaded": _dino_model is not None and _sam2_predictor is not None,
        "optimization": "cpu_2_threads_fp32"
    }


def reset_model_cache() -> None:
    """Reset model cache to free memory"""
    global _dino_model, _sam2_predictor
    
    if _dino_model is not None or _sam2_predictor is not None:
        logger.info("Resetting GroundingDINO + SAM2 model cache")
        _dino_model = None
        _sam2_predictor = None
        gc.collect()
