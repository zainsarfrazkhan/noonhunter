"""Monitor stock availability changes for tracked products."""
from __future__ import annotations

from typing import Dict, List

from src.database.db_manager import db_manager
from src.database.models import Product, TrackedProduct
from src.scraper.noon_scraper import NoonScraper
from src.scraper.product_parser import ProductParser
from src.utils.logger import get_logger

log = get_logger(__name__)


class StockMonitor:
    """Detect in-stock / out-of-stock transitions."""

    def __init__(self, scraper: NoonScraper | None = None):
        self._scraper = scraper or NoonScraper()
        self._parser = ProductParser()

    def check_stock(self, product_id: str) -> Dict:
        """Return current stock status for *product_id*."""
        with db_manager.session() as db:
            product = db.query(Product).filter_by(product_id=product_id).first()
            if not product or not product.product_url:
                return {"error": "Product not found."}

            old_available = product.is_available
            url = product.product_url

        try:
            soup = self._scraper.fetch(url)
            data = self._parser.parse_product_page(soup, url)
        except Exception as exc:
            log.error(f"Stock check failed for {product_id}: {exc}")
            return {"error": str(exc)}

        changed = old_available != data.is_available
        status = "in_stock" if data.is_available else "out_of_stock"

        if changed:
            with db_manager.session() as db:
                product = db.query(Product).filter_by(product_id=product_id).first()
                if product:
                    product.is_available = data.is_available

            log.info(
                f"Stock change for {product_id}: "
                f"{'in stock' if data.is_available else 'out of stock'}"
            )

        return {
            "product_id": product_id,
            "status": status,
            "is_available": data.is_available,
            "changed": changed,
        }

    def check_all(self) -> List[Dict]:
        """Check stock for all actively tracked products."""
        with db_manager.session() as db:
            tracked = db.query(TrackedProduct).filter_by(is_active=True).all()
            product_ids = [t.product_id for t in tracked]

        return [self.check_stock(pid) for pid in product_ids]

    def get_out_of_stock(self) -> List[Dict]:
        """Return all tracked products that are currently out of stock."""
        with db_manager.session() as db:
            products = (
                db.query(Product)
                .join(TrackedProduct, Product.product_id == TrackedProduct.product_id)
                .filter(
                    TrackedProduct.is_active == True,
                    Product.is_available == False,
                )
                .all()
            )
            return [
                {
                    "product_id": p.product_id,
                    "name": p.name,
                    "product_url": p.product_url,
                }
                for p in products
            ]
