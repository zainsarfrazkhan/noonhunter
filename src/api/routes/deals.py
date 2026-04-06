"""Deals and discount endpoints."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter

from src.analyzer.deal_detector import DealDetector
from src.api.schemas import DealResponse

router = APIRouter(prefix="/deals", tags=["Deals"])

_detector = DealDetector()


@router.get("", response_model=DealResponse)
def get_deals(query: str = "", min_discount: float = 10.0, limit: int = 50) -> DealResponse:
    """Return current best deals sorted by discount percentage."""
    products = _detector.get_top_deals(query=query, min_discount=min_discount, limit=limit)
    return DealResponse(
        products=[
            {
                "product_id": p.product_id,
                "name": p.name,
                "brand": p.brand,
                "current_price": p.current_price,
                "original_price": p.original_price,
                "discount_pct": p.discount_pct,
                "rating": p.rating,
                "url": p.product_url,
                "image_url": p.image_url,
            }
            for p in products
        ],
        count=len(products),
    )


@router.get("/flash", response_model=DealResponse)
def get_flash_sales(limit: int = 20) -> DealResponse:
    """Return flash sale / limited-time offer products."""
    products = _detector.get_flash_sales(limit=limit)
    return DealResponse(
        products=[
            {
                "product_id": p.product_id,
                "name": p.name,
                "current_price": p.current_price,
                "discount_pct": p.discount_pct,
                "url": p.product_url,
            }
            for p in products
        ],
        count=len(products),
    )


@router.get("/hot", response_model=DealResponse)
def get_hot_deals(limit: int = 20) -> DealResponse:
    """Return hot deals (≥30% discount)."""
    products = _detector.get_hot_deals(limit=limit)
    return DealResponse(
        products=[
            {
                "product_id": p.product_id,
                "name": p.name,
                "current_price": p.current_price,
                "discount_pct": p.discount_pct,
                "url": p.product_url,
            }
            for p in products
        ],
        count=len(products),
    )
