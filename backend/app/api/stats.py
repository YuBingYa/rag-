"""监控统计端点（管理员）：缓存命中率 / 限流状态。"""
from fastapi import APIRouter, Depends

from app.api.deps import get_current_admin
from app.core.cache import retrieval_cache
from app.core.config import settings
from app.core.ratelimit import rate_limiter

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def stats(admin=Depends(get_current_admin)):
    total = retrieval_cache.hits + retrieval_cache.misses
    return {
        "cache": {
            "hits": retrieval_cache.hits,
            "misses": retrieval_cache.misses,
            "size": retrieval_cache.size,
            "maxsize": settings.retrieval_cache_size,
            "hit_rate": round(retrieval_cache.hits / total, 4) if total else 0.0,
        },
        "rate_limit": {
            "limit_per_minute": settings.rate_limit_per_minute,
            "active_users": rate_limiter.active_keys,
        },
    }
