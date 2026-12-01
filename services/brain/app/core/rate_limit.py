"""Sliding-window rate limiter protecting auth, upload, and API endpoints."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass(frozen=True)
class RateLimitVerdict:
    allowed: bool
    limit: int
    remaining: int
    retry_after_sec: int


class InMemoryRateLimiter:
    """Thread-safe sliding-window HTTP rate limiter keyed by (bucket, client_ip)."""

    def __init__(self, window_sec: float = 60.0) -> None:
        self._window_sec = window_sec
        self._events: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def clear(self) -> None:
        with self._lock:
            self._events.clear()

    def check(self, bucket: str, client_ip: str, limit: int) -> RateLimitVerdict:
        now = time.monotonic()
        cutoff = now - self._window_sec
        key = (bucket, client_ip or "unknown")
        with self._lock:
            q = self._events[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                oldest = q[0]
                retry_after = max(1, int(self._window_sec - (now - oldest)) + 1)
                return RateLimitVerdict(
                    allowed=False,
                    limit=limit,
                    remaining=0,
                    retry_after_sec=retry_after,
                )
            q.append(now)
            remaining = max(0, limit - len(q))
            return RateLimitVerdict(
                allowed=True,
                limit=limit,
                remaining=remaining,
                retry_after_sec=0,
            )


_limiter = InMemoryRateLimiter()


def get_rate_limiter() -> InMemoryRateLimiter:
    return _limiter


def reset_rate_limiter() -> None:
    _limiter.clear()
