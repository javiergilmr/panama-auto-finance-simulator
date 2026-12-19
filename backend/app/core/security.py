"""Admin authentication and in-memory rate limiting."""

import secrets
import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import Header, HTTPException, Request, status

from app.core.config import get_settings

_WINDOW_SECONDS = 60
_MAX_TRACKED_CLIENTS = 10_000


class RateLimiter:
    """Sliding one-minute window per client. State is per process (the API runs one worker)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._clock = clock

    def allow(self, key: str, limit: int) -> bool:
        now = self._clock()
        with self._lock:
            if len(self._hits) > _MAX_TRACKED_CLIENTS:
                self._hits = {
                    k: h for k, h in self._hits.items() if h and now - h[-1] < _WINDOW_SECONDS
                }
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= _WINDOW_SECONDS:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _enforce(key: str, limit: int) -> None:
    if not limiter.allow(key, limit):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many requests. Try again in a minute.",
            headers={"Retry-After": str(_WINDOW_SECONDS)},
        )


def rate_limit(request: Request) -> None:
    _enforce(f"read:{_client(request)}", get_settings().rate_limit_per_minute)


def write_rate_limit(request: Request) -> None:
    _enforce(f"write:{_client(request)}", get_settings().write_rate_limit_per_minute)


def require_admin(x_admin_api_key: str = Header(default="")) -> None:
    expected = get_settings().admin_api_key
    if not expected:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Administrative endpoints are disabled."
        )
    if not secrets.compare_digest(x_admin_api_key.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid administrative API key.")
