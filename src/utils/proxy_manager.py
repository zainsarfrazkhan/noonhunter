"""Proxy rotation manager."""
from __future__ import annotations

import itertools
import random
from typing import Dict, List, Optional


class ProxyManager:
    """Rotate through a list of HTTP/HTTPS proxies.

    Parameters
    ----------
    proxies:
        List of proxy URLs, e.g. ``["http://1.2.3.4:8080", ...]``.
    strategy:
        ``"round_robin"`` (default) or ``"random"``.
    """

    def __init__(self, proxies: List[str] | None = None, strategy: str = "round_robin"):
        self._proxies = proxies or []
        self._strategy = strategy
        self._cycle = itertools.cycle(self._proxies) if self._proxies else None

    @property
    def available(self) -> bool:
        """Return True if at least one proxy is configured."""
        return bool(self._proxies)

    def get_proxy(self) -> Optional[Dict[str, str]]:
        """Return the next proxy dict suitable for *httpx* or *requests*."""
        if not self._proxies:
            return None

        if self._strategy == "random":
            proxy_url = random.choice(self._proxies)
        else:
            proxy_url = next(self._cycle)  # type: ignore[arg-type]

        return {"http://": proxy_url, "https://": proxy_url}

    def add_proxy(self, proxy_url: str) -> None:
        """Add a proxy to the pool at runtime."""
        self._proxies.append(proxy_url)
        self._cycle = itertools.cycle(self._proxies)

    def remove_proxy(self, proxy_url: str) -> None:
        """Remove a proxy (e.g., when it fails)."""
        self._proxies = [p for p in self._proxies if p != proxy_url]
        self._cycle = itertools.cycle(self._proxies) if self._proxies else None
