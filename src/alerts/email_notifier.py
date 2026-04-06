"""Send email notifications for price drops via SMTP."""
from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict

from config.settings import settings
from src.utils.logger import get_logger

log = get_logger(__name__)


class EmailNotifier:
    """Send price-drop alert emails via SMTP."""

    def send_alert(self, alert: Dict) -> bool:
        """Send an email notification for a triggered *alert*.

        Parameters
        ----------
        alert:
            Dict with keys: ``email``, ``product_name``, ``current_price``,
            ``target_price``, ``product_url``.

        Returns
        -------
        bool
            True if sent successfully, False otherwise.
        """
        if not settings.email_enabled:
            log.warning("Email notifications not configured (check SMTP settings).")
            return False

        recipient = alert.get("email")
        if not recipient:
            log.warning("Alert has no email recipient.")
            return False

        subject = f"🎉 Price Drop Alert – {alert.get('product_name', 'Product')}"
        body = self._build_email_body(alert)

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.smtp_from or settings.smtp_username
            msg["To"] = recipient

            html_part = MIMEText(body, "html")
            msg.attach(html_part)

            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.login(settings.smtp_username, settings.smtp_password)
                server.sendmail(msg["From"], recipient, msg.as_string())

            log.info(f"Email alert sent to {recipient} for {alert.get('product_id')}")
            return True

        except Exception as exc:
            log.error(f"Failed to send email alert: {exc}")
            return False

    # ---------------------------------------------------------------- private
    @staticmethod
    def _build_email_body(alert: Dict) -> str:
        return f"""
<html>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
  <div style="background: linear-gradient(135deg, #f7941e 0%, #ffcb05 100%);
              padding: 20px; border-radius: 8px 8px 0 0;">
    <h1 style="color: white; margin: 0;">🎉 Price Drop Alert!</h1>
    <p style="color: white; margin: 5px 0 0;">noon.com UAE</p>
  </div>

  <div style="padding: 20px; background: #f9f9f9; border: 1px solid #e0e0e0;">
    <h2 style="color: #333;">{alert.get('product_name', 'Product')}</h2>

    <table style="width: 100%; border-collapse: collapse;">
      <tr>
        <td style="padding: 8px; color: #666;">Your Target Price:</td>
        <td style="padding: 8px; font-weight: bold; color: #f7941e;">
          AED {alert.get('target_price', 0):.2f}
        </td>
      </tr>
      <tr style="background: #fff3cd;">
        <td style="padding: 8px; color: #666;">Current Price:</td>
        <td style="padding: 8px; font-weight: bold; color: #28a745; font-size: 1.3em;">
          AED {alert.get('current_price', 0):.2f} 🔥
        </td>
      </tr>
    </table>

    <div style="text-align: center; margin-top: 20px;">
      <a href="{alert.get('product_url', 'https://www.noon.com')}"
         style="background: #f7941e; color: white; padding: 12px 24px;
                text-decoration: none; border-radius: 4px; font-weight: bold;">
        View on noon.com →
      </a>
    </div>
  </div>

  <div style="padding: 10px 20px; background: #f0f0f0; border-radius: 0 0 8px 8px;
              font-size: 0.85em; color: #666;">
    <p>This alert was sent by NoonHunter. To manage your alerts, visit the dashboard.</p>
  </div>
</body>
</html>
"""
