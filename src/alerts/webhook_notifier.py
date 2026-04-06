"""Send webhook / Discord / Slack notifications for price alerts."""
from __future__ import annotations

import json
from typing import Dict, Optional
from urllib.parse import urlparse

import httpx

from src.utils.logger import get_logger

log = get_logger(__name__)

_DISCORD_HOSTNAME = "discord.com"


def _is_discord_webhook(url: str) -> bool:
    """Return True only when the URL's hostname exactly matches discord.com."""
    try:
        hostname = urlparse(url).hostname or ""
        return hostname == _DISCORD_HOSTNAME or hostname.endswith(f".{_DISCORD_HOSTNAME}")
    except Exception:
        return False


class WebhookNotifier:
    """Post price-drop notifications to Discord or Slack webhooks."""

    def send(self, webhook_url: str, alert: Dict) -> bool:
        """Send *alert* to *webhook_url*.

        Auto-detects Discord vs Slack format from the URL hostname.
        """
        if not webhook_url:
            return False

        payload = (
            self._discord_payload(alert)
            if _is_discord_webhook(webhook_url)
            else self._slack_payload(alert)
        )

        try:
            resp = httpx.post(
                webhook_url,
                json=payload,
                timeout=10,
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            log.info(f"Webhook sent to {webhook_url[:40]}... for {alert.get('product_id')}")
            return True
        except Exception as exc:
            log.error(f"Webhook notification failed: {exc}")
            return False

    def send_alert(self, alert: Dict) -> bool:
        """Send to webhook URL stored in *alert['webhook_url']*."""
        url = alert.get("webhook_url")
        if not url:
            return False
        return self.send(url, alert)

    # ---------------------------------------------------------------- payloads
    @staticmethod
    def _discord_payload(alert: Dict) -> Dict:
        name = alert.get("product_name", "Product")
        current = alert.get("current_price", 0)
        target = alert.get("target_price", 0)
        url = alert.get("product_url", "https://www.noon.com")

        return {
            "embeds": [
                {
                    "title": f"Price Drop Alert - {name}",
                    "url": url,
                    "color": 15258703,  # orange
                    "fields": [
                        {
                            "name": "Current Price",
                            "value": f"**AED {current:.2f}**",
                            "inline": True,
                        },
                        {
                            "name": "Your Target",
                            "value": f"AED {target:.2f}",
                            "inline": True,
                        },
                    ],
                    "footer": {"text": "NoonHunter - noon.com UAE"},
                }
            ]
        }

    @staticmethod
    def _slack_payload(alert: Dict) -> Dict:
        name = alert.get("product_name", "Product")
        current = alert.get("current_price", 0)
        target = alert.get("target_price", 0)
        url = alert.get("product_url", "https://www.noon.com")

        return {
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"Price Drop Alert - {name}",
                    },
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Current Price:*\nAED {current:.2f}"},
                        {"type": "mrkdwn", "text": f"*Your Target:*\nAED {target:.2f}"},
                    ],
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "View on noon.com"},
                            "url": url,
                        }
                    ],
                },
            ]
        }
