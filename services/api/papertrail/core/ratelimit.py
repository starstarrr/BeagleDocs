"""In-process sliding-window rate limiter (per key). Single-instance by design; for multiple replicas put the
same limits at the edge (Cloudflare rate-limiting rules) — documented in docs/SECURITY.md."""

from __future__ import annotations

import time
from collections import deque
from threading import Lock

from papertrail.core.errors import RateLimited


class RateLimiter:
    def __init__(self, limit: int, window_seconds: float, max_keys: int = 50_000) -> None:
        self.limit = limit
        self.window = window_seconds
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = Lock()

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._hits.get(key)
            if q is None:
                if len(self._hits) >= self.max_keys:  # bound memory under key-spraying
                    self._evict(now)
                q = self._hits[key] = deque()
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                raise RateLimited("Too many requests, slow down")
            q.append(now)

    def _evict(self, now: float) -> None:
        stale = [k for k, q in self._hits.items() if not q or now - q[-1] > self.window]
        for k in stale:
            del self._hits[k]
        if len(self._hits) >= self.max_keys:
            self._hits.clear()


auth_limiter = RateLimiter(limit=10, window_seconds=60)
upload_limiter = RateLimiter(limit=30, window_seconds=3600)
agent_limiter = RateLimiter(limit=20, window_seconds=300)
demo_limiter = RateLimiter(limit=5, window_seconds=3600)
api_limiter = RateLimiter(limit=300, window_seconds=60)
