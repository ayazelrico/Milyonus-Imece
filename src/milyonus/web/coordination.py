"""Optional cross-process rate limits.

SQLite WAL plus ``BEGIN IMMEDIATE`` is the default and works across processes
that share ``web.db``. Set ``MILYONUS_REDIS_URL`` to move the counter to Redis.
If Redis is configured but the client library is missing, the caller is told
and SQLite remains in use.
"""

from __future__ import annotations

import os
from typing import Any, Protocol


class RateBackend(Protocol):
    def allow(self, key: str, *, limit: int, window: float) -> bool: ...


class RedisRateLimiter:
    """INCR + PEXPIRE window. Fails closed (deny) if Redis errors mid-request."""

    def __init__(self, url: str) -> None:
        import redis

        self._redis = redis.Redis.from_url(url, socket_timeout=1.0)

    def allow(self, key: str, *, limit: int, window: float) -> bool:
        name = f"milyonus:rl:{key}"
        try:
            count = int(self._redis.incr(name))
            if count == 1:
                self._redis.pexpire(name, max(1, int(window * 1000)))
        except Exception:
            return False
        return count <= limit


def redis_rate_backend() -> RateBackend | None:
    url = os.environ.get("MILYONUS_REDIS_URL", "").strip()
    if not url:
        return None
    try:
        return RedisRateLimiter(url)
    except ImportError:
        from milyonus.web.log import log_event

        log_event(
            "redis.unavailable",
            detail="MILYONUS_REDIS_URL is set but the redis extra is not installed",
        )
        return None
    except Exception as exc:
        from milyonus.web.log import log_event

        log_event("redis.unavailable", detail=type(exc).__name__)
        return None


def attach_remote_limiter(store: Any) -> None:
    store.remote_rate_limit = redis_rate_backend()
