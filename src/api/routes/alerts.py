"""Alert management endpoints."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from src.alerts.alert_manager import AlertManager
from src.alerts.email_notifier import EmailNotifier
from src.alerts.webhook_notifier import WebhookNotifier
from src.api.schemas import AlertCreateRequest, AlertListResponse, AlertResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"])

_manager = AlertManager()
_email = EmailNotifier()
_webhook = WebhookNotifier()


@router.post("", response_model=AlertResponse)
def create_alert(req: AlertCreateRequest) -> AlertResponse:
    """Create a price-drop alert for *product_id*."""
    result = _manager.create_alert(
        product_id=req.product_id,
        target_price=req.target_price,
        email=req.email,
        webhook_url=req.webhook_url,
    )
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return AlertResponse(
        alert_id=result["alert_id"],
        product_id=result["product_id"],
        target_price=result["target_price"],
        email=req.email,
        webhook_url=req.webhook_url,
        is_active=True,
    )


@router.get("", response_model=AlertListResponse)
def list_alerts(active_only: bool = True) -> AlertListResponse:
    """List all (active) price alerts."""
    alerts = _manager.get_alerts(active_only=active_only)
    return AlertListResponse(
        alerts=[AlertResponse(**a) for a in alerts],
        count=len(alerts),
    )


@router.delete("/{alert_id}")
def delete_alert(alert_id: int) -> Dict[str, Any]:
    """Deactivate alert *alert_id*."""
    success = _manager.delete_alert(alert_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
    return {"success": True, "alert_id": alert_id}


@router.post("/check")
def check_alerts() -> Dict[str, Any]:
    """Manually trigger alert check and send notifications."""
    triggered = _manager.check_all_alerts()
    sent = 0
    for alert in triggered:
        if alert.get("email"):
            if _email.send_alert(alert):
                sent += 1
        if alert.get("webhook_url"):
            if _webhook.send_alert(alert):
                sent += 1
    return {
        "triggered": len(triggered),
        "notifications_sent": sent,
        "alerts": triggered,
    }
