"""Track price changes for noon.com products over time."""
from __future__ import annotations

import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from src.database.db_manager import db_manager
from src.database.models import Product, TrackedProduct
from src.scraper.noon_scraper import NoonScraper
from src.scraper.product_parser import ProductParser
from src.tracker.price_history import PriceHistoryManager
from src.utils.logger import get_logger

log = get_logger(__name__)


class PriceTracker:
    """Orchestrate product tracking: fetch → diff → persist.

    Parameters
    ----------
    scraper:
        Optional custom :class:`NoonScraper` to reuse.
    """

    def __init__(self, scraper: NoonScraper | None = None):
        self._scraper = scraper or NoonScraper()
        self._parser = ProductParser()
        self._history = PriceHistoryManager()

    # ---------------------------------------------------------------- add/remove
    def add_product(self, product_url: str) -> Optional[str]:
        """Start tracking *product_url*.  Returns the product_id or None."""
        log.info(f"Adding product to tracking: {product_url}")
        try:
            soup = self._scraper.fetch(product_url)
            data = self._parser.parse_product_page(soup, product_url)
        except Exception as exc:
            log.error(f"Failed to fetch product for tracking: {exc}")
            return None

        if not data.product_id:
            log.warning("Could not extract product ID from URL.")
            return None

        with db_manager.session() as db:
            # Upsert product
            product = db.query(Product).filter_by(product_id=data.product_id).first()
            if not product:
                product = Product(product_id=data.product_id)
                db.add(product)

            product.name = data.name
            product.brand = data.brand
            product.category = data.category
            product.seller = data.seller
            product.current_price = data.current_price
            product.original_price = data.original_price
            product.discount_pct = data.discount_pct
            product.rating = data.rating
            product.review_count = data.review_count
            product.image_url = data.image_url
            product.product_url = data.product_url
            product.is_available = data.is_available
            product.delivery_info = data.delivery_info

            # Upsert tracked record
            tracked = db.query(TrackedProduct).filter_by(product_id=data.product_id).first()
            if not tracked:
                tracked = TrackedProduct(
                    product_id=data.product_id,
                    product_url=product_url,
                    is_active=True,
                )
                db.add(tracked)
            else:
                tracked.is_active = True

            # Record initial price
            if data.current_price:
                self._history.record(
                    db,
                    data.product_id,
                    data.current_price,
                    data.original_price,
                    data.discount_pct,
                    data.is_available,
                )

        log.info(f"Now tracking product {data.product_id}: {data.name}")
        return data.product_id

    def remove_product(self, product_id: str) -> bool:
        """Stop tracking *product_id*."""
        with db_manager.session() as db:
            tracked = db.query(TrackedProduct).filter_by(product_id=product_id).first()
            if not tracked:
                return False
            tracked.is_active = False
        log.info(f"Stopped tracking product {product_id}.")
        return True

    # ---------------------------------------------------------------- check/update
    def check_product(self, product_id: str) -> Dict:
        """Re-scrape a tracked product and record price change if any."""
        with db_manager.session() as db:
            product = db.query(Product).filter_by(product_id=product_id).first()
            if not product or not product.product_url:
                return {"error": "Product not found."}

            old_price = product.current_price
            old_available = product.is_available

        try:
            soup = self._scraper.fetch(product.product_url)
            data = self._parser.parse_product_page(soup, product.product_url)
        except Exception as exc:
            log.error(f"Failed to fetch product {product_id}: {exc}")
            return {"error": str(exc)}

        change_info: Dict = {
            "product_id": product_id,
            "name": data.name,
            "old_price": old_price,
            "new_price": data.current_price,
            "price_changed": old_price != data.current_price,
            "availability_changed": old_available != data.is_available,
        }

        with db_manager.session() as db:
            product = db.query(Product).filter_by(product_id=product_id).first()
            if product:
                product.current_price = data.current_price
                product.original_price = data.original_price
                product.discount_pct = data.discount_pct
                product.is_available = data.is_available
                product.updated_at = datetime.datetime.utcnow()

            if data.current_price and data.current_price != old_price:
                self._history.record(
                    db,
                    product_id,
                    data.current_price,
                    data.original_price,
                    data.discount_pct,
                    data.is_available,
                )

            tracked = db.query(TrackedProduct).filter_by(product_id=product_id).first()
            if tracked:
                tracked.last_checked_at = datetime.datetime.utcnow()

        log.info(
            f"Checked {product_id}: "
            f"{old_price} → {data.current_price} AED "
            f"({'changed' if change_info['price_changed'] else 'no change'})"
        )
        return change_info

    def check_all(self) -> List[Dict]:
        """Check all actively tracked products."""
        with db_manager.session() as db:
            tracked = (
                db.query(TrackedProduct).filter_by(is_active=True).all()
            )
            product_ids = [t.product_id for t in tracked]

        results = []
        for pid in product_ids:
            results.append(self.check_product(pid))
        return results

    def get_tracked_products(self) -> List[Dict]:
        """Return a list of all tracked products."""
        with db_manager.session() as db:
            products = (
                db.query(Product)
                .join(TrackedProduct, Product.product_id == TrackedProduct.product_id)
                .filter(TrackedProduct.is_active == True)
                .all()
            )
            return [
                {
                    "product_id": p.product_id,
                    "name": p.name,
                    "current_price": p.current_price,
                    "product_url": p.product_url,
                    "is_available": p.is_available,
                }
                for p in products
            ]
