"""Product search, details, and comparison endpoints."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException

from src.api.schemas import (
    CompareRequest,
    ProductResponse,
    SearchRequest,
    SearchResponse,
)
from src.analyzer.price_comparator import PriceComparator
from src.scraper.noon_scraper import NoonScraper
from src.scraper.product_parser import ProductParser
from src.scraper.search_engine import SearchEngine

router = APIRouter(prefix="/products", tags=["Products"])

_search_engine = SearchEngine()
_comparator = PriceComparator(_search_engine)
_scraper = NoonScraper()
_parser = ProductParser()


@router.post("/search", response_model=SearchResponse)
def search_products(req: SearchRequest) -> SearchResponse:
    """Search noon.com for products matching the query."""
    results = _search_engine.search(
        query=req.query,
        page=req.page,
        min_price=req.min_price,
        max_price=req.max_price,
        min_rating=req.min_rating,
        brand=req.brand,
        sort_by=req.sort_by,
    )
    return SearchResponse(
        query=req.query,
        page=req.page,
        results=[
            {
                "product_id": p.product_id,
                "name": p.name,
                "brand": p.brand,
                "current_price": p.current_price,
                "original_price": p.original_price,
                "discount_pct": p.discount_pct,
                "rating": p.rating,
                "review_count": p.review_count,
                "url": p.product_url,
                "image_url": p.image_url,
                "is_available": p.is_available,
            }
            for p in results
        ],
        count=len(results),
    )


@router.get("/{product_id}")
def get_product(product_id: str) -> Dict[str, Any]:
    """Fetch live product details from noon.com by product ID."""
    from src.database.db_manager import db_manager
    from src.database.models import Product as ProductModel

    with db_manager.session() as db:
        product = db.query(ProductModel).filter_by(product_id=product_id).first()
        if product:
            return {
                "product_id": product.product_id,
                "name": product.name,
                "brand": product.brand,
                "category": product.category,
                "seller": product.seller,
                "current_price": product.current_price,
                "original_price": product.original_price,
                "discount_pct": product.discount_pct,
                "rating": product.rating,
                "review_count": product.review_count,
                "image_url": product.image_url,
                "product_url": product.product_url,
                "is_available": product.is_available,
                "delivery_info": product.delivery_info,
            }

    raise HTTPException(status_code=404, detail="Product not found. Try tracking it first.")


@router.post("/compare")
def compare_products(req: CompareRequest) -> Dict[str, Any]:
    """Compare prices of products matching *query*."""
    return _comparator.compare_by_query(req.query, req.limit)
