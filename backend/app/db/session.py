from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

# SQLite（本地开发）默认用其单连接策略即可；Postgres（生产）启用连接池
_engine_kwargs: dict = {"echo": False, "pool_pre_ping": True}
if settings.effective_database_url.startswith("postgresql"):
    _engine_kwargs.update(
        pool_size=settings.db_pool_size, max_overflow=settings.db_max_overflow
    )

engine = create_async_engine(settings.effective_database_url, **_engine_kwargs)

async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db():
    """FastAPI 依赖：每次请求一个异步会话。"""
    async with async_session_factory() as session:
        yield session
