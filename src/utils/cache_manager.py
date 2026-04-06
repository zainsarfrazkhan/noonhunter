"""In-memory LRU cache with optional Redis backend."""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from cachetools import LRUCache, TTLCache


class CacheManager:
    """Two-tier cache: in-memory TTL LRU → optional Redis.

    Parameters
    ----------
    ttl:
        Cache TTL in seconds (default 300).
    max_size:
        Maximum items in the in-memory cache.
    redis_url:
        Optional Redis connection URL.
    """

    def __init__(
        self,
        ttl: int = 300,
        max_size: int = 512,
        redis_url: Optional[str] = None,
    ):
        self._cache: TTLCache = TTLCache(maxsize=max_size, ttl=ttl)
        self._ttl = ttl
        self._redis = None

        if redis_url:
            try:
                import redis  # type: ignore

                self._redis = redis.from_url(redis_url, decode_responses=True)
                self._redis.ping()
            except Exception:
                self._redis = None

    # ---------------------------------------------------------------- public
    def get(self, key: str) -> Optional[Any]:
        """Retrieve a cached value. Returns *None* if missing or expired."""
        # 1 – in-memory
        value = self._cache.get(key)
        if value is not None:
            return value

        # 2 – Redis fallback
        if self._redis:
            raw = self._redis.get(key)
            if raw:
                value = json.loads(raw)
                self._cache[key] = value  # warm in-memory
                return value

        return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Store a value in cache."""
        self._cache[key] = value

        if self._redis:
            try:
                self._redis.setex(
                    key,
                    ttl or self._ttl,
                    json.dumps(value, default=str),
                )
            except Exception:
                pass

    def delete(self, key: str) -> None:
        """Remove a key from all cache layers."""
        self._cache.pop(key, None)
        if self._redis:
            try:
                self._redis.delete(key)
            except Exception:
                pass

    def clear(self) -> None:
        """Clear the entire in-memory cache."""
        self._cache.clear()

    @property
    def redis_available(self) -> bool:
        """Return True if Redis is connected."""
        return self._redis is not None
