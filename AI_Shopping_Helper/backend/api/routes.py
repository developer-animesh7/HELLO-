"""
Basic API routes for product operations.
Minimal implementation for testing Visual Search integration.
"""
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import os, json
from pydantic import BaseModel

router = APIRouter()
_catalog_cache: Dict[str, Any] | None = None


def _load_catalog() -> Dict[str, Any]:
    global _catalog_cache
    if _catalog_cache is not None:
        return _catalog_cache
    path = os.path.join("data", "products.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # support either a list or an object with 'products'
            if isinstance(data, dict) and isinstance(data.get("products"), list):
                data = data["products"]
            # index by id (string)
            idx = {str(p.get("id")): p for p in data if isinstance(p, dict) and p.get("id") is not None}
            _catalog_cache = idx
        except Exception:
            _catalog_cache = {}
    else:
        _catalog_cache = {}
    return _catalog_cache

class ProductIdsRequest(BaseModel):
    product_ids: List[int]

class Product(BaseModel):
    id: int
    name: str
    category: str
    price: float
    image_url: str
    url: str
    description: str = ""

@router.post("/products/batch")
async def get_products_by_ids(request: ProductIdsRequest):
    """Get products by IDs from products.json (demo mode)."""
    catalog = _load_catalog()
    results = []
    for pid in request.product_ids:
        p = catalog.get(str(pid))
        if not p:
            # fallback placeholder if not in JSON
            results.append({
                "id": pid,
                "name": f"Product {pid}",
                "category": "Unknown",
                "price": 0.0,
                "image_url": f"https://via.placeholder.com/300x300?text=Product+{pid}",
                "url": f"https://example.com/product/{pid}",
                "description": "",
            })
            continue
        # normalize fields
        results.append({
            "id": p.get("id"),
            "name": p.get("name") or p.get("product_name") or p.get("title") or f"Product {pid}",
            "category": p.get("category") or "",
            "price": p.get("price") or 0.0,
            "currency": p.get("currency") or "",
            "image_url": p.get("image_url") or p.get("image") or "",
            "url": p.get("url") or p.get("product_url") or "",
            "brand": p.get("brand") or "",
            "description": p.get("description") or "",
        })
    return results

@router.get("/categories")
async def get_categories():
    """Get all product categories"""
    return [
        "Smartphone",
        "Laptop",
        "Headphones",
        "Watch",
        "Camera",
        "Tablet",
        "Speaker",
        "TV",
        "Gaming Console",
        "Accessories"
    ]

@router.get("/products/{product_id}")
async def get_product(product_id: int):
    """Get single product by ID - stub"""
    return {
        "id": product_id,
        "name": f"Product {product_id}",
        "category": "Electronics",
        "price": 999.99,
        "image_url": f"https://via.placeholder.com/300x300?text=Product+{product_id}",
        "url": f"https://example.com/product/{product_id}",
        "description": f"Product details for {product_id}"
    }
