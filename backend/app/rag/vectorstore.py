"""向量库抽象：默认 Chroma（两端通用）。

扩展点：接入 pgvector 时，在 get_vectorstore() 里按 settings.vector_db
分支返回 langchain_postgres.PGVector 即可，调用方无需改动。
"""
from pathlib import Path

from app.core.config import settings
from app.core.paths import BACKEND_DIR
from app.rag.embeddings import get_embeddings

_store = None


def _chroma_dir() -> str:
    p = Path(settings.chroma_persist_dir)
    if not p.is_absolute():
        p = BACKEND_DIR / p
    return str(p)


def get_vectorstore():
    global _store
    if settings.vector_db != "chroma":
        raise NotImplementedError(
            f"向量库后端 '{settings.vector_db}' 尚未实现，当前仅支持 chroma；"
            "pgvector 将在 Linux 上线阶段补充。"
        )
    if _store is None:
        from langchain_chroma import Chroma

        _store = Chroma(
            embedding_function=get_embeddings(),
            collection_name=settings.chroma_collection,
            persist_directory=_chroma_dir(),
        )
    return _store
