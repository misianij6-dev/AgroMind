"""In-process sliding-window limiter for sign-in and password-reset abuse (brute force, email flooding).

Keyed by account email and by client IP, so it works the same whether or not the account exists
(no account enumeration). State is per process; the API runs as a single process.
"""
import threading
import time
from collections import defaultdict, deque


class SlidingWindow:
    def __init__(self, limit: int, window_s: float):
        self.limit, self.window = limit, window_s
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, q: deque[float], now: float) -> None:
        while q and q[0] <= now - self.window:
            q.popleft()

    def blocked_for(self, key: str) -> int:
        """Seconds until another attempt is allowed (0 = allowed now)."""
        now = time.monotonic()
        with self._lock:
            q = self._hits.get(key)
            if not q:
                return 0
            self._trim(q, now)
            return int(q[0] + self.window - now) + 1 if len(q) >= self.limit else 0

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 50_000:
                self._hits.clear()
            q = self._hits[key]
            self._trim(q, now)
            q.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)


# 5 wrong passwords per account per 15 minutes; 30 failures per IP per 15 minutes
login_failures_by_email = SlidingWindow(5, 15 * 60)
login_failures_by_ip = SlidingWindow(30, 15 * 60)
# 3 reset emails per account per hour; 10 reset requests per IP per hour
reset_requests_by_email = SlidingWindow(3, 60 * 60)
reset_requests_by_ip = SlidingWindow(10, 60 * 60)

ALL = (login_failures_by_email, login_failures_by_ip, reset_requests_by_email, reset_requests_by_ip)


def clear_all() -> None:
    for w in ALL:
        with w._lock:
            w._hits.clear()
