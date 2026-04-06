"""Detect best deals, flash sales, and high-discount products."""
from __future__ import annotations

from typing import List, Optional

from config.settings import settings
from src.scraper.product_parser import ProductData
from src.scraper.search_engine import SearchEngine
from src.utils.logger import get_logger

log = get_logger(__name__)

_FLASH_KEYWORDS = ["flash sale", "flash", "limited offer", "deal of the day", "today's deal"]


class DealDetector:
    """Find deals, flash sales, and top discounts on noon.com."""

    def __init__(self, search_engine: SearchEngine | None = None):
        self._search = search_engine or SearchEngine()

    # ---------------------------------------------------------------- public
    def get_top_deals(
        self,
        query: str = "",
        min_discount: float | None = None,
        limit: int = 50,
    ) -> List[ProductData]:
        """Return products sorted by discount percentage (highest first).

        Parameters
        ----------
        query:
            Search keyword (default: empty – broad search).
        min_discount:
            Minimum discount percentage to include.
        limit:
            Maximum number of results.
        """
        threshold = min_discount or settings.min_discount_pct

        products = self._search.search_all_pages(
            query or "deals sale discount",
            max_pages=3,
            sort_by="popularity",
        )

        deals = [
            p for p in products
            if p.discount_pct is not None and p.discount_pct >= threshold
        ]
        deals.sort(key=lambda p: p.discount_pct or 0, reverse=True)
        return deals[:limit]

    def get_hot_deals(self, limit: int = 20) -> List[ProductData]:
        """Return products with discount ≥ ``hot_deal_discount_pct`` setting."""
        return self.get_top_deals(min_discount=settings.hot_deal_discount_pct, limit=limit)

    def get_flash_sales(self, limit: int = 20) -> List[ProductData]:
        """Attempt to find flash sale products via keyword search."""
        results: List[ProductData] = []
        for kw in ["flash sale", "daily deal", "limited offer"]:
            found = self._search.search(kw, sort_by="newest")
            results.extend(found)
            if len(results) >= limit:
                break

        # De-duplicate by product_id
        seen: set = set()
        unique: List[ProductData] = []
        for p in results:
            if p.product_id and p.product_id not in seen:
                seen.add(p.product_id)
                unique.append(p)

        # Sort by discount
        unique.sort(key=lambda p: p.discount_pct or 0, reverse=True)
        return unique[:limit]

    @staticmethod
    def rank_by_value(products: List[ProductData]) -> List[ProductData]:
        """Score products by value (discount % × rating) and sort."""

        def score(p: ProductData) -> float:
            disc = p.discount_pct or 0
            rat = p.rating or 3.0
            return disc * rat

        return sorted(products, key=score, reverse=True)
