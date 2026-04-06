"""Rate limiter for polite scraping."""
from __future__ import annotations

import asyncio
import time
from threading import Lock
from typing import Optional


class RateLimiter:
    """Token-bucket rate limiter.

    Parameters
    ----------
    calls_per_second:
        Maximum number of requests allowed per second.
    min_interval:
        Minimum seconds between consecutive requests (overrides calls_per_second
        when explicitly provided).
    """

    def __init__(self, calls_per_second: float = 0.5, min_interval: Optional[float] = None):
        self._min_interval = min_interval or (1.0 / calls_per_second)
        self._last_call: float = 0.0
        self._lock = Lock()
        self._async_lock: Optional[asyncio.Lock] = None

    def _get_async_lock(self) -> asyncio.Lock:
        """Lazily create the asyncio.Lock on first async use."""
        if self._async_lock is None:
            self._async_lock = asyncio.Lock()
        return self._async_lock

    # ------------------------------------------------------------------ sync
    def wait(self) -> None:
        """Block until the next call is allowed."""
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_call
            if elapsed < self._min_interval:
                time.sleep(self._min_interval - elapsed)
            self._last_call = time.monotonic()

    def __call__(self, func):
        """Decorator – wrap a synchronous function with rate limiting."""
        from functools import wraps

        @wraps(func)
        def wrapper(*args, **kwargs):
            self.wait()
            return func(*args, **kwargs)

        return wrapper

    # --------------------------------------------------------------- async
    async def async_wait(self) -> None:
        """Async-friendly wait (safe for concurrent coroutines)."""
        async with self._get_async_lock():
            now = time.monotonic()
            elapsed = now - self._last_call
            if elapsed < self._min_interval:
                await asyncio.sleep(self._min_interval - elapsed)
            self._last_call = time.monotonic()
