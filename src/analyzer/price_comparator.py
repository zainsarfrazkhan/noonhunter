"""Compare prices of similar products across sellers on noon.com."""
from __future__ import annotations

from typing import Dict, List, Optional

from src.scraper.product_parser import ProductData
from src.scraper.search_engine import SearchEngine
from src.utils.logger import get_logger

log = get_logger(__name__)


class PriceComparator:
    """Compare product prices across different sellers and variants."""

    def __init__(self, search_engine: SearchEngine | None = None):
        self._search = search_engine or SearchEngine()

    def compare_by_query(
        self, query: str, limit: int = 20
    ) -> Dict:
        """Search *query* and return a price comparison summary."""
        products = self._search.search_all_pages(query, max_pages=2)
        if not products:
            return {"query": query, "products": [], "summary": {}}

        # Filter products with a valid price
        priced = [p for p in products if p.current_price]
        if not priced:
            return {"query": query, "products": [], "summary": {}}

        priced.sort(key=lambda p: p.current_price)

        prices = [p.current_price for p in priced]
        summary = {
            "count": len(priced),
            "min_price": min(prices),
            "max_price": max(prices),
            "avg_price": round(sum(prices) / len(prices), 2),
            "cheapest": {
                "name": priced[0].name,
                "price": priced[0].current_price,
                "seller": priced[0].seller,
                "url": priced[0].product_url,
            },
            "most_expensive": {
                "name": priced[-1].name,
                "price": priced[-1].current_price,
                "seller": priced[-1].seller,
                "url": priced[-1].product_url,
            },
        }

        return {
            "query": query,
            "products": [self._product_dict(p) for p in priced[:limit]],
            "summary": summary,
        }

    def compare_products(self, products: List[ProductData]) -> Dict:
        """Given a pre-fetched list, return a comparison report."""
        priced = [p for p in products if p.current_price]
        if not priced:
            return {"products": [], "summary": {}}

        priced.sort(key=lambda p: p.current_price)
        prices = [p.current_price for p in priced]

        return {
            "products": [self._product_dict(p) for p in priced],
            "summary": {
                "count": len(priced),
                "min_price": min(prices),
                "max_price": max(prices),
                "avg_price": round(sum(prices) / len(prices), 2),
            },
        }

    # ---------------------------------------------------------------- private
    @staticmethod
    def _product_dict(p: ProductData) -> Dict:
        return {
            "product_id": p.product_id,
            "name": p.name,
            "brand": p.brand,
            "seller": p.seller,
            "current_price": p.current_price,
            "original_price": p.original_price,
            "discount_pct": p.discount_pct,
            "rating": p.rating,
            "review_count": p.review_count,
            "url": p.product_url,
        }
