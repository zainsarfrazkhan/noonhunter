"""Analytics and trend endpoints."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter

from src.analyzer.deal_detector import DealDetector
from src.analyzer.trend_analyzer import TrendAnalyzer

router = APIRouter(prefix="/analytics", tags=["Analytics"])

_trends = TrendAnalyzer()
_deals = DealDetector()


@router.get("/trends")
def get_trends(category: str = "", limit: int = 30) -> Dict[str, Any]:
    """Return trending products, optionally filtered by category."""
    products = _trends.get_trending(category=category, limit=limit)
    return {
        "category": category or "all",
        "trending": [
            {
                "product_id": p.product_id,
                "name": p.name,
                "brand": p.brand,
                "current_price": p.current_price,
                "rating": p.rating,
                "review_count": p.review_count,
                "url": p.product_url,
            }
            for p in products
        ],
        "count": len(products),
    }


@router.get("/bestsellers")
def get_bestsellers(category: str = "", limit: int = 30) -> Dict[str, Any]:
    """Return bestselling products by review count."""
    products = _trends.get_bestsellers(category=category, limit=limit)
    return {
        "bestsellers": [
            {
                "product_id": p.product_id,
                "name": p.name,
                "current_price": p.current_price,
                "rating": p.rating,
                "review_count": p.review_count,
                "url": p.product_url,
            }
            for p in products
        ],
        "count": len(products),
    }


@router.get("/category/{category}")
def category_analytics(category: str, limit: int = 10) -> Dict[str, Any]:
    """Comprehensive analytics for a noon.com category."""
    trending = _trends.get_trending(category=category, limit=limit)
    deals = _deals.get_top_deals(query=category, limit=limit)
    top_rated = _trends.get_top_rated(limit=limit)

    def _fmt(p):
        return {
            "product_id": p.product_id,
            "name": p.name,
            "current_price": p.current_price,
            "discount_pct": p.discount_pct,
            "rating": p.rating,
            "url": p.product_url,
        }

    return {
        "category": category,
        "trending": [_fmt(p) for p in trending],
        "deals": [_fmt(p) for p in deals],
        "top_rated": [_fmt(p) for p in top_rated],
    }
