"""A tiny in-memory rate limiter (sliding one-minute window per visitor).

Stops one visitor from overloading the free server. Memory-only is fine for a single
server process; a multi-server setup would need Redis instead.
"""

import time
from collections import defaultdict, deque
from threading import Lock


class RateLimiter:
    def __init__(self, per_minute: int = 10, window_s: float = 60.0):
        self.per_minute = per_minute
        self.window_s = window_s
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window_s:
                hits.popleft()
            if len(hits) >= self.per_minute:
                return False
            hits.append(now)
            if len(self._hits) > 10_000:  # forget idle visitors so memory stays small
                for k in [k for k, v in self._hits.items() if not v]:
                    del self._hits[k]
            return True
