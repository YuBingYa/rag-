"""文档摄入：解析 → 分块 → 向量化 → 入库（后台异步执行）。"""
import asyncio
import json
from typing import Any

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.chunk import Chunk
from app.models.document import Document
from app.core.cache import retrieval_cache
from app.rag.bm25 import bm25
from app.rag.loaders import load_document
from app.rag.splitter import split_documents
from app.rag.vectorstore import get_vectorstore


def _process_and_store(doc_id: int, file_path: str, course_name: str = "") -> list[dict[str, Any]]:
    """同步执行：解析 + 分块 + 向量化 + 写入向量库（CPU 密集，跑在线程池）。"""
    docs = load_document(file_path)
    chunks = split_documents(docs)

    ids = [f"doc_{doc_id}_chunk_{i}" for i in range(len(chunks))]
    for i, chunk in enumerate(chunks):
        chunk.metadata["document_id"] = doc_id
        chunk.metadata["chunk_index"] = i
        chunk.metadata["course_name"] = course_name or ""

    get_vectorstore().add_documents(chunks, ids=ids)

    return [
        {
            "vector_id": ids[i],
            "content": chunks[i].page_content,
            "chunk_index": i,
            "page": chunks[i].metadata.get("page"),
            "course_name": course_name or "",
            "metadata": chunks[i].metadata,
        }
        for i in range(len(chunks))
    ]


async def ingest_document(doc_id: int, file_path: str, course_name: str = "") -> None:
    """后台任务入口：把分块写入业务库，并更新文档状态。"""
    async with async_session_factory() as session:
        doc = await session.get(Document, doc_id)
        try:
            items = await asyncio.to_thread(_process_and_store, doc_id, file_path, course_name)
            for it in items:
                session.add(
                    Chunk(
                        document_id=doc_id,
                        vector_id=it["vector_id"],
                        content=it["content"],
                        chunk_index=it["chunk_index"],
                        course_name=it.get("course_name", ""),
                        page=it["page"],
                        metadata_json=json.dumps(
                            it["metadata"], ensure_ascii=False, default=str
                        ),
                    )
                )
            doc.status = "ready"
            doc.chunk_count = len(items)
            await session.commit()
            await bm25.invalidate()
            retrieval_cache.clear()
        except Exception as exc:  # noqa: BLE001
            doc.status = "failed"
            doc.error = str(exc)[:500]
            await session.commit()


async def delete_document(doc_id: int) -> None:
    """删除文档：先删向量库分块，再删业务库记录。"""
    async with async_session_factory() as session:
        chunks = (
            await session.execute(select(Chunk).where(Chunk.document_id == doc_id))
        ).scalars().all()
        vector_ids = [c.vector_id for c in chunks]

        if vector_ids:
            await asyncio.to_thread(get_vectorstore().delete, ids=vector_ids)

        for c in chunks:
            await session.delete(c)

        doc = await session.get(Document, doc_id)
        if doc is not None:
            await session.delete(doc)
        await session.commit()
        await bm25.invalidate()
        retrieval_cache.clear()
