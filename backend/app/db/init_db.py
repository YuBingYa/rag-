"""建表 + 种子数据（管理员 admin/123456）。"""
from sqlalchemy import inspect, select, text

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import async_session_factory, engine
from app.models import Chunk, Conversation, Document, Message, User  # noqa: F401  导入以注册到 metadata

# 已有 SQLite 库缺列时补齐（create_all 不会修改已存在的表；生产 Postgres 全新库无需此步）
_MIGRATIONS = {
    "documents": [
        ("course_name", "VARCHAR(100) DEFAULT ''"),
        ("doc_type", "VARCHAR(32) DEFAULT ''"),
        ("file_path", "VARCHAR(500) DEFAULT ''"),
    ],
    "chunks": [
        ("course_name", "VARCHAR(100) DEFAULT ''"),
    ],
}


def _migrate_sqlite(sync_conn) -> None:
    if sync_conn.dialect.name != "sqlite":
        return
    insp = inspect(sync_conn)
    existing = insp.get_table_names()
    for table, columns in _MIGRATIONS.items():
        if table not in existing:
            continue
        current = {c["name"] for c in insp.get_columns(table)}
        for col_name, col_ddl in columns:
            if col_name not in current:
                sync_conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}"))


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate_sqlite)

    async with async_session_factory() as session:
        result = await session.execute(
            select(User).where(User.username == "admin")
        )
        if result.scalar_one_or_none() is None:
            session.add(
                User(
                    username="admin",
                    hashed_password=hash_password("123456"),
                    role="admin",
                )
            )
            await session.commit()
