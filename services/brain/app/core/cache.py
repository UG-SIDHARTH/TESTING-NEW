"""Bounded TTL+LRU in-memory cache for deterministic simulation and AI outputs."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Any


class TTLCache:
    """Thread-safe bounded LRU+TTL response cache with hit/miss counters."""

    def __init__(self, maxsize: int = 128, ttl_sec: float = 300.0) -> None:
        self._maxsize = max(1, maxsize)
        self._ttl_sec = max(1.0, ttl_sec)
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._hits = 0
        self._misses = 0
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        now = time.monotonic()
        with self._lock:
            item = self._store.get(key)
            if item is None:
                self._misses += 1
                return None
            expires_at, value = item
            if now >= expires_at:
                self._store.pop(key, None)
                self._misses += 1
                return None
            self._store.move_to_end(key)
            self._hits += 1
            return value

    def set(self, key: str, value: Any) -> None:
        expires_at = time.monotonic() + self._ttl_sec
        with self._lock:
            self._store[key] = (expires_at, value)
            self._store.move_to_end(key)
            while len(self._store) > self._maxsize:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self._hits = 0
            self._misses = 0

    def stats(self) -> dict[str, int | float]:
        with self._lock:
            return {
                "hits": self._hits,
                "misses": self._misses,
                "entries": len(self._store),
                "ttl_sec": self._ttl_sec,
                "maxsize": self._maxsize,
            }


simulation_cache = TTLCache(maxsize=128, ttl_sec=600.0)
brain_response_cache = TTLCache(maxsize=128, ttl_sec=300.0)


def reset_all_caches() -> None:
    simulation_cache.clear()
    brain_response_cache.clear()
