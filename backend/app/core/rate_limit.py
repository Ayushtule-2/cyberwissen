"""Lightweight in-process fixed-window rate limiter.

Suitable for a single-instance prototype. For multi-instance deployments,
back this with Redis (e.g. via the ``limits`` library) so counters are shared.
"""

import threading
import time
from dataclasses import dataclass, field
from typing import Dict, Tuple


@dataclass
class _Window:
    count: int = 0
    reset_at: float = 0.0


@dataclass
class FixedWindowRateLimiter:
    requests: int
    window_seconds: int
    _buckets: Dict[str, _Window] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def check(self, key: str) -> Tuple[bool, int]:
        """Return ``(allowed, retry_after_seconds)`` for the given client key."""
        now = time.monotonic()
        with self._lock:
            window = self._buckets.get(key)
            if window is None or now >= window.reset_at:
                window = _Window(count=0, reset_at=now + self.window_seconds)
                self._buckets[key] = window

            window.count += 1
            if window.count > self.requests:
                return False, max(1, int(window.reset_at - now))
            return True, 0

    def prune(self) -> None:
        """Drop expired buckets to bound memory (call periodically/opportunistically)."""
        now = time.monotonic()
        with self._lock:
            expired = [k for k, w in self._buckets.items() if now >= w.reset_at]
            for k in expired:
                del self._buckets[k]
