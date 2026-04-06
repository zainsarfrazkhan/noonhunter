#!/usr/bin/env python3
"""CLI script to check and send price drop alerts."""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import schedule
import time

from src.alerts.alert_manager import AlertManager
from src.alerts.email_notifier import EmailNotifier
from src.alerts.webhook_notifier import WebhookNotifier
from src.database.migrations import init_db
from src.tracker.price_tracker import PriceTracker
from src.utils.logger import get_logger
from config.settings import settings

log = get_logger(__name__)


def check_and_notify():
    """Run one round of price checks and notifications."""
    log.info("Running alert check…")

    # First update all tracked product prices
    tracker = PriceTracker()
    tracker.check_all()

    # Then check alerts against updated prices
    manager = AlertManager()
    email_notifier = EmailNotifier()
    webhook_notifier = WebhookNotifier()

    triggered = manager.check_all_alerts()
    log.info(f"{len(triggered)} alert(s) triggered.")

    for alert in triggered:
        if alert.get("email"):
            email_notifier.send_alert(alert)
        if alert.get("webhook_url"):
            webhook_notifier.send_alert(alert)


def main():
    init_db()
    log.info(
        f"Alert scheduler started. "
        f"Check interval: {settings.alert_check_interval_minutes} minutes."
    )

    # Run immediately on start
    check_and_notify()

    # Schedule recurring checks
    schedule.every(settings.alert_check_interval_minutes).minutes.do(check_and_notify)

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
