"""RAG 问答链路：混合检索 → 重排(可选) → 组装提示词 → LLM 流式生成。

检索策略：
1. 稠密向量（Chroma）Top-K
2. 关键词 BM25（jieba 分词）Top-K
3. RRF 融合两者排名，取前 retrieval_top_k 个片段
4. 可选 bge-reranker 精排（默认关闭）
"""
import asyncio
import json
import re
import time
from datetime import datetime, timezone
from typing import Any, AsyncIterator

from sqlalchemy import select

from app.core.cache import retrieval_cache
from app.core.config import settings
from app.core.llm_provider import get_llm
from app.core.logging import logger
from app.core.review_prompts import get_review_prompt
from app.db.session import async_session_factory
from app.models.chunk import Chunk
from app.models.conversation import Conversation
from app.models.document import Document
from app.models.message import Message
from app.rag.bm25 import bm25
from app.rag.vectorstore import get_vectorstore

CITE_RE = re.compile(r"\[(\d+)\](?!\()")


def _vector_id_of(doc: Any) -> str:
    """从向量检索返回的 Document 中取回 vector_id。"""
    if getattr(doc, "id", None):
        return doc.id
    meta = getattr(doc, "metadata", None) or {}
    return f"doc_{meta.get('document_id')}_chunk_{meta.get('chunk_index')}"


def _vector_search(query: str, k: int, course_filter: str | None = None) -> list[str]:
    where = {"course_name": course_filter} if course_filter else None
    hits = get_vectorstore().similarity_search_with_score(query, k=k, filter=where)
    return [_vector_id_of(doc) for doc, _ in hits]


def _rrf_fuse(a: list[str], b: list[str], k: int = 60) -> list[str]:
    """Reciprocal Rank Fusion：合并两种检索的排名，返回去重后的统一排序。"""
    scores: dict[str, float] = {}
    for rank, vid in enumerate(a):
        scores[vid] = scores.get(vid, 0.0) + 1.0 / (k + rank + 1)
    for rank, vid in enumerate(b):
        scores[vid] = scores.get(vid, 0.0) + 1.0 / (k + rank + 1)
    return [vid for vid, _ in sorted(scores.items(), key=lambda x: -x[1])]


async def _fetch_chunks(vector_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not vector_ids:
        return {}
    async with async_session_factory() as session:
        rows = (
            await session.execute(
                select(Chunk, Document.title)
                .join(Document, Chunk.document_id == Document.id)
                .where(Chunk.vector_id.in_(vector_ids))
            )
        ).all()
    return {
        chunk.vector_id: {
            "chunk_id": chunk.id,
            "content": chunk.content,
            "page": chunk.page,
            "document_title": title or chunk.vector_id,
        }
        for chunk, title in rows
    }


async def retrieve(
    query: str,
    top_k: int | None = None,
    course_filter: str | None = None,
) -> list[dict[str, Any]]:
    """混合检索，返回带 [n] 编号的引用片段列表（带缓存 + 并行检索 + 课程过滤）。"""
    top_k = top_k or settings.retrieval_top_k
    cache_key = f"{top_k}:{course_filter or ''}:{query.strip()}"
    cached = retrieval_cache.get(cache_key)
    if cached is not None:
        logger.info("retrieve cache_hit query=%.40s", query)
        return cached

    start = time.perf_counter()
    # 向量与关键词检索相互独立，并行执行以降低首字延迟；两路都按课程过滤
    vector_ids, bm25_ids = await asyncio.gather(
        asyncio.to_thread(_vector_search, query, top_k * 2, course_filter),
        bm25.search(query, top_k * 2, course_filter),
    )
    fused = _rrf_fuse(vector_ids, bm25_ids)[:top_k]

    chunk_map = await _fetch_chunks(fused)
    docs = [chunk_map[vid] for vid in fused if vid in chunk_map]

    if settings.rerank_enabled and len(docs) > 1:
        from app.rag.rerank import rerank

        docs = await asyncio.to_thread(rerank, query, docs)

    result = [{"index": i + 1, **d} for i, d in enumerate(docs)]
    retrieval_cache.set(cache_key, result)
    logger.info(
        "retrieve done query=%.40s top_k=%d candidates=%d latency_ms=%.1f",
        query, top_k, len(result), (time.perf_counter() - start) * 1000,
    )
    return result


def _build_context(citations: list[dict[str, Any]]) -> str:
    lines = []
    for c in citations:
        src = c["document_title"]
        if c.get("page") is not None:
            src += f" 第{c['page']}页"
        lines.append(f"[{c['index']}] (来源：{src})\n{c['content']}")
    return "\n\n".join(lines)


def _format_history(messages: list[Message]) -> str:
    if not messages:
        return ""
    return "\n".join(
        f"{'用户' if m.role == 'user' else '助手'}：{m.content}" for m in messages
    )


def build_messages(
    question: str,
    citations: list[dict[str, Any]],
    history: list[Message],
    review_mode: str = "default",
):
    from langchain_core.messages import HumanMessage, SystemMessage

    context = _build_context(citations) if citations else "（知识库中暂无相关内容）"
    parts = [f"【参考资料】\n{context}"]
    hist = _format_history(history)
    if hist:
        parts.insert(0, f"【历史对话】\n{hist}")
    parts.append(f"【用户问题】\n{question}")
    return [
        SystemMessage(content=get_review_prompt(review_mode)),
        HumanMessage(content="\n\n".join(parts)),
    ]


def _extract_chunk_content(content: Any) -> str:
    """兼容不同 LLM 流式 chunk 的 content 类型（str / list[dict]）。"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out: list[str] = []
        for part in content:
            if isinstance(part, dict):
                out.append(part.get("text", ""))
            elif part is not None:
                out.append(str(part))
        return "".join(out)
    return str(content) if content else ""


async def stream_chat(
    question: str,
    *,
    user_id: int,
    conversation_id: int | None = None,
    provider: str | None = None,
    course_filter: str | None = None,
    review_mode: str = "default",
) -> AsyncIterator[dict[str, Any]]:
    """流式问答，产出 SSE 事件字典：token / citations / done / error。"""
    start = time.perf_counter()
    # 1) 会话 + 历史
    history: list[Message] = []
    if conversation_id:
        async with async_session_factory() as session:
            conv = await session.get(Conversation, conversation_id)
            if conv is None or conv.user_id != user_id:
                yield {"type": "error", "message": "会话不存在或无权访问"}
                return
            conv_id = conv.id
            rows = (
                await session.execute(
                    select(Message)
                    .where(Message.conversation_id == conv_id)
                    .order_by(Message.id.desc())
                    .limit(settings.history_window)
                )
            ).scalars().all()
            history = list(reversed(rows))
    else:
        async with async_session_factory() as session:
            title = question[:20] + ("…" if len(question) > 20 else "")
            conv = Conversation(user_id=user_id, title=title)
            session.add(conv)
            await session.commit()
            await session.refresh(conv)
            conv_id = conv.id

    # 2) 持久化用户消息
    async with async_session_factory() as session:
        session.add(
            Message(conversation_id=conv_id, role="user", content=question)
        )
        conv = await session.get(Conversation, conv_id)
        conv.updated_at = datetime.now(timezone.utc)
        await session.commit()

    # 3) 检索
    try:
        citations = await retrieve(question, course_filter=course_filter)
    except Exception as exc:  # noqa: BLE001
        yield {"type": "error", "message": f"检索失败：{exc}"}
        return

    # 4) 流式生成
    try:
        llm = get_llm(provider, streaming=True)
    except Exception as exc:  # noqa: BLE001
        yield {"type": "error", "message": str(exc)}
        return

    messages = build_messages(question, citations, history, review_mode=review_mode)
    answer_parts: list[str] = []
    try:
        async for chunk in llm.astream(messages):
            content = _extract_chunk_content(chunk.content)
            if content:
                answer_parts.append(content)
                yield {"type": "token", "content": content}
    except Exception as exc:  # noqa: BLE001
        yield {"type": "error", "message": f"生成失败：{exc}"}
        return

    answer = "".join(answer_parts)

    # 5) 只保留回答中真正被引用的片段（无引用标记时回退为全部）
    referenced = {int(m.group(1)) for m in CITE_RE.finditer(answer)}
    final_citations = [c for c in citations if c["index"] in referenced]
    if not final_citations:
        final_citations = citations

    # 6) 持久化助手消息
    async with async_session_factory() as session:
        assistant = Message(
            conversation_id=conv_id,
            role="assistant",
            content=answer,
            provider=provider or settings.default_llm_provider,
            citations_json=json.dumps(final_citations, ensure_ascii=False),
        )
        session.add(assistant)
        conv = await session.get(Conversation, conv_id)
        conv.updated_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(assistant)
        message_id = assistant.id

    logger.info(
        "chat done conv_id=%d provider=%s answer_len=%d cites=%d latency_ms=%.1f",
        conv_id,
        provider or settings.default_llm_provider,
        len(answer),
        len(final_citations),
        (time.perf_counter() - start) * 1000,
    )
    yield {"type": "citations", "citations": final_citations}
    yield {"type": "done", "conversation_id": conv_id, "message_id": message_id}
