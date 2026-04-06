"""Manage user price-drop alerts."""
from __future__ import annotations

import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from src.database.db_manager import db_manager
from src.database.models import Alert, Product
from src.utils.logger import get_logger

log = get_logger(__name__)


class AlertManager:
    """CRUD for price alerts and trigger logic."""

    # ---------------------------------------------------------------- CRUD
    def create_alert(
        self,
        product_id: str,
        target_price: float,
        email: Optional[str] = None,
        webhook_url: Optional[str] = None,
    ) -> Dict:
        """Create a new price-drop alert for *product_id*."""
        with db_manager.session() as db:
            # Verify the product exists
            product = db.query(Product).filter_by(product_id=product_id).first()
            if not product:
                return {"error": f"Product {product_id} not found."}

            alert = Alert(
                product_id=product_id,
                target_price=target_price,
                email=email,
                webhook_url=webhook_url,
                is_active=True,
            )
            db.add(alert)
            db.flush()
            alert_id = alert.id

        log.info(f"Alert {alert_id} created: {product_id} @ {target_price} AED")
        return {"alert_id": alert_id, "product_id": product_id, "target_price": target_price}

    def get_alerts(self, active_only: bool = True) -> List[Dict]:
        """Return all alerts."""
        with db_manager.session() as db:
            q = db.query(Alert)
            if active_only:
                q = q.filter(Alert.is_active == True)
            return [self._alert_dict(a) for a in q.all()]

    def delete_alert(self, alert_id: int) -> bool:
        """Deactivate alert *alert_id*."""
        with db_manager.session() as db:
            alert = db.query(Alert).filter_by(id=alert_id).first()
            if not alert:
                return False
            alert.is_active = False
        return True

    # ---------------------------------------------------------------- checking
    def check_all_alerts(self) -> List[Dict]:
        """Check all active alerts against current product prices.

        Returns list of triggered alert dicts.
        """
        with db_manager.session() as db:
            alerts = (
                db.query(Alert)
                .filter(Alert.is_active == True)
                .all()
            )

            triggered = []
            for alert in alerts:
                product = db.query(Product).filter_by(product_id=alert.product_id).first()
                if not product or product.current_price is None:
                    continue

                if product.current_price <= alert.target_price:
                    triggered.append(
                        {
                            "alert_id": alert.id,
                            "product_id": alert.product_id,
                            "product_name": product.name,
                            "target_price": alert.target_price,
                            "current_price": product.current_price,
                            "email": alert.email,
                            "webhook_url": alert.webhook_url,
                            "product_url": product.product_url,
                        }
                    )
                    alert.triggered_at = datetime.datetime.utcnow()
                    alert.is_active = False  # one-shot alert

        log.info(f"Alert check complete: {len(triggered)} triggered.")
        return triggered

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _alert_dict(a: Alert) -> Dict:
        return {
            "alert_id": a.id,
            "product_id": a.product_id,
            "target_price": a.target_price,
            "email": a.email,
            "webhook_url": a.webhook_url,
            "is_active": a.is_active,
            "triggered_at": str(a.triggered_at) if a.triggered_at else None,
            "created_at": str(a.created_at),
        }
