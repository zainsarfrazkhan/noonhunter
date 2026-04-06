"""Store and retrieve historical price data."""
from __future__ import annotations

import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from src.database.models import PriceHistory, Product
from src.utils.logger import get_logger

log = get_logger(__name__)


class PriceHistoryManager:
    """CRUD operations for price history records."""

    def record(
        self,
        db: Session,
        product_id: str,
        price: float,
        original_price: Optional[float] = None,
        discount_pct: Optional[float] = None,
        is_available: bool = True,
    ) -> PriceHistory:
        """Insert a new price snapshot."""
        record = PriceHistory(
            product_id=product_id,
            price=price,
            original_price=original_price,
            discount_pct=discount_pct,
            is_available=is_available,
        )
        db.add(record)
        db.flush()
        log.debug(f"Price recorded for {product_id}: {price} AED")
        return record

    def get_history(
        self,
        db: Session,
        product_id: str,
        limit: int = 100,
        since: Optional[datetime.datetime] = None,
    ) -> List[PriceHistory]:
        """Fetch price history for *product_id* (most recent first)."""
        q = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.recorded_at.desc())
        )
        if since:
            q = q.filter(PriceHistory.recorded_at >= since)
        return q.limit(limit).all()

    def get_stats(self, db: Session, product_id: str) -> Dict[str, Optional[float]]:
        """Return min/max/avg price statistics."""
        records = self.get_history(db, product_id, limit=1000)
        prices = [r.price for r in records if r.price is not None]
        if not prices:
            return {"min": None, "max": None, "avg": None, "count": 0}

        return {
            "min": min(prices),
            "max": max(prices),
            "avg": round(sum(prices) / len(prices), 2),
            "count": len(prices),
        }
