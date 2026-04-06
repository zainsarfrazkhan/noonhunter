"""Crawl noon.com categories and subcategories."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from config.settings import settings
from src.scraper.noon_scraper import NoonScraper
from src.utils.helpers import clean_text
from src.utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class Category:
    """Represents a noon.com category or subcategory."""

    name: str
    url: str
    level: int = 0
    parent: Optional[str] = None
    subcategories: List["Category"] = field(default_factory=list)


class CategoryCrawler:
    """Discover and crawl noon.com's category tree."""

    _BASE = "https://www.noon.com/uae-en/"

    def __init__(self, scraper: NoonScraper | None = None):
        self._scraper = scraper or NoonScraper()

    def get_top_categories(self) -> List[Category]:
        """Fetch the main navigation categories from the noon.com homepage."""
        try:
            soup = self._scraper.fetch(self._BASE)
        except Exception as exc:
            log.error(f"Failed to fetch homepage: {exc}")
            return []

        categories: List[Category] = []

        # Main nav links
        nav_items = soup.select(
            "nav a[href*='/uae-en/'], "
            "[data-qa='main-nav'] a, "
            ".sc-nav a[href*='noon.com']"
        )

        seen: set = set()
        for item in nav_items:
            href = item.get("href", "")
            name = clean_text(item.get_text())
            if not name or not href or href in seen:
                continue
            # Skip utility links
            if any(
                kw in href.lower()
                for kw in ["login", "cart", "wishlist", "account", "help", "track"]
            ):
                continue
            seen.add(href)
            categories.append(
                Category(
                    name=name,
                    url=href if href.startswith("http") else f"https://www.noon.com{href}",
                )
            )

        log.info(f"Discovered {len(categories)} top-level categories.")
        return categories

    def get_subcategories(self, category: Category) -> List[Category]:
        """Crawl subcategories from a category landing page."""
        try:
            soup = self._scraper.fetch(category.url)
        except Exception as exc:
            log.error(f"Failed to fetch category {category.url}: {exc}")
            return []

        subcats: List[Category] = []
        # Left-hand filter panel typically contains sub-cats
        links = soup.select(
            "[data-qa='category-filter'] a, "
            ".sc-filter-panel a[href*='/uae-en/'], "
            "aside a[href*='/uae-en/']"
        )
        seen: set = set()
        for link in links:
            href = link.get("href", "")
            name = clean_text(link.get_text())
            if not name or href in seen or href == category.url:
                continue
            seen.add(href)
            subcats.append(
                Category(
                    name=name,
                    url=href if href.startswith("http") else f"https://www.noon.com{href}",
                    level=category.level + 1,
                    parent=category.name,
                )
            )

        log.info(f"Category '{category.name}' → {len(subcats)} subcategories.")
        return subcats

    def crawl_all(self, max_depth: int = 2) -> List[Category]:
        """Recursively crawl categories up to *max_depth* levels."""
        top = self.get_top_categories()

        def _recurse(cats: List[Category], depth: int) -> None:
            if depth <= 0:
                return
            for cat in cats:
                cat.subcategories = self.get_subcategories(cat)
                _recurse(cat.subcategories, depth - 1)

        _recurse(top, max_depth)
        return top
