"""进程内 TTL + LRU 缓存（无 Redis 部署方案的轻量实现）。

线程安全（加锁），get/set 均为 O(1) 的字典操作，可直接在 async 代码里同步调用。
"""
import threading
import time
from collections import OrderedDict
from typing import Any, Optional

from app.core.config import settings


class TTLCache:
    def __init__(self, maxsize: int = 512, ttl: float = 600.0) -> None:
        self._data: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._maxsize = maxsize
        self._ttl = ttl
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                self.misses += 1
                return None
            expires, value = item
            if expires < time.time():
                del self._data[key]
                self.misses += 1
                return None
            self._data.move_to_end(key)  # LRU：命中前移
            self.hits += 1
            return value

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        with self._lock:
            self._data[key] = (time.time() + (ttl if ttl is not None else self._ttl), value)
            self._data.move_to_end(key)
            while len(self._data) > self._maxsize:
                self._data.popitem(last=False)  # 淘汰最久未用

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._data)


# 检索结果缓存：embedding 是 CPU 密集项，相同/相近问题命中后直接复用
retrieval_cache = TTLCache(
    maxsize=settings.retrieval_cache_size, ttl=settings.retrieval_cache_ttl
)
