"""Price tracking and history endpoints."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException

from src.api.schemas import (
    PriceHistoryResponse,
    TrackRequest,
    TrackResponse,
)
from src.tracker.price_history import PriceHistoryManager
from src.tracker.price_tracker import PriceTracker
from src.database.db_manager import db_manager
from src.database.models import PriceHistory

router = APIRouter(prefix="/track", tags=["Tracking"])

_tracker = PriceTracker()
_history_mgr = PriceHistoryManager()


@router.post("", response_model=TrackResponse)
def start_tracking(req: TrackRequest) -> TrackResponse:
    """Start tracking a noon.com product by URL."""
    product_id = _tracker.add_product(req.product_url)
    if product_id:
        return TrackResponse(
            product_id=product_id,
            message=f"Product {product_id} is now being tracked.",
            success=True,
        )
    return TrackResponse(
        product_id=None,
        message="Failed to track product. Check the URL and try again.",
        success=False,
    )


@router.get("/{product_id}/history", response_model=PriceHistoryResponse)
def get_price_history(product_id: str, limit: int = 100) -> PriceHistoryResponse:
    """Return price history for a tracked product."""
    with db_manager.session() as db:
        history = _history_mgr.get_history(db, product_id, limit=limit)
        stats = _history_mgr.get_stats(db, product_id)

    if not history:
        raise HTTPException(
            status_code=404,
            detail=f"No price history for product {product_id}.",
        )

    return PriceHistoryResponse(
        product_id=product_id,
        history=[
            {
                "price": h.price,
                "original_price": h.original_price,
                "discount_pct": h.discount_pct,
                "is_available": h.is_available,
                "recorded_at": h.recorded_at,
            }
            for h in history
        ],
        stats=stats,
    )


@router.get("")
def list_tracked() -> Dict[str, Any]:
    """List all actively tracked products."""
    return {"products": _tracker.get_tracked_products()}


@router.delete("/{product_id}")
def stop_tracking(product_id: str) -> Dict[str, Any]:
    """Stop tracking *product_id*."""
    success = _tracker.remove_product(product_id)
    return {"success": success, "product_id": product_id}
