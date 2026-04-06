"""Search noon.com by keyword with filters and pagination."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

from config.settings import settings
from src.scraper.noon_scraper import NoonScraper
from src.scraper.product_parser import ProductData, ProductParser
from src.utils.logger import get_logger

log = get_logger(__name__)


class SearchEngine:
    """Search noon.com UAE catalogue.

    Parameters
    ----------
    scraper:
        Optional pre-initialised :class:`NoonScraper` instance.
    """

    _BASE = "https://www.noon.com/uae-en/search/"

    def __init__(self, scraper: NoonScraper | None = None):
        self._scraper = scraper or NoonScraper()
        self._parser = ProductParser()

    # ---------------------------------------------------------------- public
    def search(
        self,
        query: str,
        page: int = 1,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        min_rating: Optional[float] = None,
        brand: Optional[str] = None,
        sort_by: str = "popularity",
    ) -> List[ProductData]:
        """Search noon.com and return a list of :class:`ProductData` objects.

        Parameters
        ----------
        query:
            Keyword(s) to search for.
        page:
            Results page number (1-indexed).
        min_price / max_price:
            Optional price filter in AED.
        min_rating:
            Minimum product rating (0–5).
        brand:
            Filter by brand name.
        sort_by:
            One of ``popularity``, ``price_asc``, ``price_desc``, ``newest``,
            ``rating``.
        """
        params: Dict[str, Any] = {"q": query}
        if page > 1:
            params["page"] = page
        if sort_by:
            params["sort"] = self._sort_param(sort_by)

        url = f"{self._BASE}?{urlencode(params)}"
        log.info(f"Searching noon.com: q={query!r} page={page}")

        try:
            soup = self._scraper.fetch(url)
        except Exception as exc:
            log.error(f"Search request failed: {exc}")
            return []

        # Product cards are rendered in various containers
        cards = soup.select(
            '[data-qa="product-card"], '
            '[class*="productCard"], '
            'article[class*="product"], '
            '.sc-product-item'
        )

        results: List[ProductData] = []
        for card in cards:
            try:
                product = self._parser.parse_search_card(card)
                if not product.name:
                    continue

                # Apply client-side filters
                if min_price and product.current_price and product.current_price < min_price:
                    continue
                if max_price and product.current_price and product.current_price > max_price:
                    continue
                if min_rating and product.rating and product.rating < min_rating:
                    continue
                if brand and product.brand and brand.lower() not in product.brand.lower():
                    continue

                results.append(product)
            except Exception as exc:
                log.warning(f"Failed to parse product card: {exc}")
                continue

        log.info(f"Found {len(results)} products for {query!r}")
        return results

    def search_all_pages(
        self,
        query: str,
        max_pages: int = 5,
        **filters,
    ) -> List[ProductData]:
        """Search across multiple pages, up to *max_pages*."""
        all_results: List[ProductData] = []
        for page in range(1, max_pages + 1):
            page_results = self.search(query, page=page, **filters)
            if not page_results:
                break
            all_results.extend(page_results)
        return all_results

    # ---------------------------------------------------------------- private
    @staticmethod
    def _sort_param(sort_by: str) -> str:
        mapping = {
            "popularity": "popularity",
            "price_asc": "price_asc",
            "price_desc": "price_desc",
            "newest": "new_arrivals",
            "rating": "rating",
        }
        return mapping.get(sort_by, "popularity")
