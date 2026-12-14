"""进程内滑动窗口限流（无 Redis 部署方案）。

单进程 + 单事件循环下，allow() 为纯同步操作（无 await），天然原子，
足够应对课程问答这种中低并发场景；多进程部署时需换 Redis 等集中式限流。
"""
import time
from collections import defaultdict, deque

from app.core.config import settings


class SlidingWindowRateLimiter:
    def __init__(self, limit: int, window: float = 60.0) -> None:
        self.limit = limit
        self.window = window
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.time()
        q = self._events[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True

    def reset(self, key: str) -> None:
        self._events.pop(key, None)

    @property
    def active_keys(self) -> int:
        return len(self._events)


rate_limiter = SlidingWindowRateLimiter(limit=settings.rate_limit_per_minute)
