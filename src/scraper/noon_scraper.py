"""Core noon.com HTTP scraper using httpx + BeautifulSoup."""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Dict, List, Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import settings
from src.utils.logger import get_logger
from src.utils.proxy_manager import ProxyManager
from src.utils.rate_limiter import RateLimiter

log = get_logger(__name__)

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4_1) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.4.1 Safari/605.1.15",
]


def _random_headers() -> Dict[str, str]:
    return {
        "User-Agent": random.choice(_USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }


class NoonScraper:
    """Async-capable scraper for noon.com.

    Uses httpx for HTTP requests and BeautifulSoup for HTML parsing.
    Implements rate-limiting, retries, and optional proxy rotation.
    """

    def __init__(
        self,
        delay: float | None = None,
        proxies: List[str] | None = None,
    ):
        self._delay = delay or settings.request_delay_seconds
        self._rate_limiter = RateLimiter(min_interval=self._delay)
        self._proxy_manager = ProxyManager(proxies or settings.proxies)
        self._client: Optional[httpx.AsyncClient] = None

    # ---------------------------------------------------------------- lifecycle
    async def __aenter__(self) -> "NoonScraper":
        self._client = httpx.AsyncClient(
            timeout=settings.request_timeout,
            follow_redirects=True,
            headers=_random_headers(),
        )
        return self

    async def __aexit__(self, *_) -> None:
        if self._client:
            await self._client.aclose()

    # ---------------------------------------------------------------- private
    def _build_client(self) -> httpx.Client:
        proxy = self._proxy_manager.get_proxy()
        return httpx.Client(
            timeout=settings.request_timeout,
            follow_redirects=True,
            headers=_random_headers(),
            proxies=proxy,
        )

    # ---------------------------------------------------------------- public (sync)
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def fetch(self, url: str) -> BeautifulSoup:
        """Fetch *url* and return a parsed BeautifulSoup tree."""
        self._rate_limiter.wait()
        log.debug(f"Fetching: {url}")
        with self._build_client() as client:
            resp = client.get(url)
            resp.raise_for_status()
        return BeautifulSoup(resp.text, "lxml")

    def fetch_html(self, url: str) -> str:
        """Return raw HTML string for *url*."""
        self._rate_limiter.wait()
        with self._build_client() as client:
            resp = client.get(url)
            resp.raise_for_status()
        return resp.text

    # ---------------------------------------------------------------- public (async)
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def async_fetch(self, url: str) -> BeautifulSoup:
        """Async variant – requires entering the async context manager first."""
        await self._rate_limiter.async_wait()
        log.debug(f"[async] Fetching: {url}")
        if self._client is None:
            raise RuntimeError("Use 'async with NoonScraper()' for async mode.")
        resp = await self._client.get(url)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "lxml")

    async def async_fetch_many(self, urls: List[str]) -> List[BeautifulSoup]:
        """Fetch multiple URLs concurrently (respects rate limiting)."""
        tasks = [self.async_fetch(u) for u in urls]
        return await asyncio.gather(*tasks, return_exceptions=False)
