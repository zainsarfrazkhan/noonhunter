"""Central configuration for NoonHunter."""
from __future__ import annotations

import os
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Noon.com ---
    noon_base_url: str = "https://www.noon.com/uae-en/"
    noon_api_base: str = "https://www.noon.com/uae-en/search/?q="

    # --- Database ---
    database_url: str = "sqlite:///./noonhunter.db"

    # --- Redis (optional) ---
    redis_url: Optional[str] = None

    # --- OpenAI ---
    openai_api_key: Optional[str] = None

    # --- SMTP ---
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: Optional[str] = None

    # --- Webhooks ---
    discord_webhook_url: Optional[str] = None
    slack_webhook_url: Optional[str] = None

    # --- Scraper ---
    request_delay_seconds: float = 2.0
    max_retries: int = 3
    request_timeout: int = 30
    proxy_list: Optional[str] = None  # comma-separated

    # --- API ---
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = False

    # --- Alerts ---
    alert_check_interval_minutes: int = 30

    # --- Cache ---
    cache_ttl_seconds: int = 300
    cache_max_size: int = 512

    # --- Deal Detection ---
    min_discount_pct: float = 10.0
    hot_deal_discount_pct: float = 30.0

    @property
    def proxies(self) -> List[str]:
        """Return list of configured proxies."""
        if not self.proxy_list:
            return []
        return [p.strip() for p in self.proxy_list.split(",") if p.strip()]

    @property
    def openai_enabled(self) -> bool:
        """Return True if OpenAI is configured."""
        return bool(self.openai_api_key)

    @property
    def email_enabled(self) -> bool:
        """Return True if SMTP email is configured."""
        return bool(self.smtp_username and self.smtp_password)


settings = Settings()
