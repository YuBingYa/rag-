"""BM25 关键词检索（jieba 中文分词），与向量检索做 RRF 融合。

设计要点：
- 索引惰性构建并缓存，文档入库/删除后调用 invalidate() 使其失效；
- 中文用 jieba 分词，英文/数字按词切分，混合文本各取所长。
"""
import asyncio
import re

import jieba
from rank_bm25 import BM25Okapi
from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.chunk import Chunk

_CJK = re.compile(r"[一-鿿]+")
_WORD = re.compile(r"[a-z0-9]+")

# jieba 首次加载会打印日志，静默之
jieba.setLogLevel(60)


def tokenize(text: str) -> list[str]:
    text = (text or "").lower()
    tokens: list[str] = []
    for seg in re.split(r"([一-鿿]+)", text):
        if not seg:
            continue
        if _CJK.fullmatch(seg):
            tokens.extend(jieba.lcut(seg))
        else:
            tokens.extend(_WORD.findall(seg))
    return [t for t in tokens if t.strip()]


class BM25Search:
    def __init__(self) -> None:
        self._index: BM25Okapi | None = None
        self._ids: list[str] = []
        self._courses: list[str] = []
        self._lock = asyncio.Lock()

    async def _build(self) -> None:
        async with async_session_factory() as session:
            rows = (
                await session.execute(
                    select(Chunk.vector_id, Chunk.content, Chunk.course_name)
                )
            ).all()
        self._ids = [r[0] for r in rows]
        self._courses = [r[2] or "" for r in rows]
        corpus = [tokenize(r[1]) for r in rows]
        self._index = BM25Okapi(corpus) if corpus else None

    async def search(self, query: str, top_k: int = 10, course_filter: str | None = None) -> list[str]:
        """返回按 BM25 得分降序排列的 vector_id 列表；course_filter 非空时仅命中对应课程。"""
        async with self._lock:
            if self._index is None:
                await self._build()
            if not self._index:
                return []
            scores = self._index.get_scores(tokenize(query))
            if course_filter:
                scores = [
                    s if c == course_filter else 0.0
                    for s, c in zip(scores, self._courses)
                ]
            ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
            return [self._ids[i] for i in ranked[:top_k] if scores[i] > 0]

    async def invalidate(self) -> None:
        async with self._lock:
            self._index = None
            self._ids = []
            self._courses = []


bm25 = BM25Search()
