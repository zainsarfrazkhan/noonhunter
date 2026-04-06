"""Analyse trending products, bestsellers, and rising items."""
from __future__ import annotations

from typing import List

from src.scraper.product_parser import ProductData
from src.scraper.search_engine import SearchEngine
from src.utils.logger import get_logger

log = get_logger(__name__)


class TrendAnalyzer:
    """Identify trending, bestselling, and newly-rising products."""

    _TREND_QUERIES = [
        "bestseller",
        "trending",
        "most popular",
        "top rated",
        "new arrivals",
    ]

    def __init__(self, search_engine: SearchEngine | None = None):
        self._search = search_engine or SearchEngine()

    # ---------------------------------------------------------------- public
    def get_trending(self, category: str = "", limit: int = 30) -> List[ProductData]:
        """Return trending products, optionally filtered by *category*."""
        query = f"{category} trending" if category else "trending"
        products = self._search.search_all_pages(query, max_pages=2, sort_by="popularity")
        return self._deduplicate(products)[:limit]

    def get_bestsellers(self, category: str = "", limit: int = 30) -> List[ProductData]:
        """Return best-selling products, sorted by review count."""
        query = f"{category} bestseller" if category else "bestseller"
        products = self._search.search(query, sort_by="popularity")
        products.sort(key=lambda p: p.review_count or 0, reverse=True)
        return products[:limit]

    def get_new_arrivals(self, category: str = "", limit: int = 30) -> List[ProductData]:
        """Return recently listed products."""
        query = f"{category} new" if category else "new arrivals"
        products = self._search.search(query, sort_by="newest")
        return products[:limit]

    def get_top_rated(self, limit: int = 30) -> List[ProductData]:
        """Return highest-rated products."""
        products = self._search.search("top rated", sort_by="rating")
        products.sort(key=lambda p: p.rating or 0, reverse=True)
        return products[:limit]

    # ---------------------------------------------------------------- private
    @staticmethod
    def _deduplicate(products: List[ProductData]) -> List[ProductData]:
        seen: set = set()
        unique: List[ProductData] = []
        for p in products:
            key = p.product_id or p.name
            if key and key not in seen:
                seen.add(key)
                unique.append(p)
        return unique
