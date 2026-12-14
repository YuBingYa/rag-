"""本地精排（可选）：bge-reranker 交叉编码器。

默认关闭（settings.rerank_enabled=False）：reranker-v2-m3 约 2.2GB，
走 hf-mirror 下载易限流，RRF 融合已能提供不错的相关性排序。
需要启用时：在 .env 设 RERANK_ENABLED=true，并确保模型已下载
（可先 `huggingface-cli download BAAI/bge-reranker-v2-m3` 或用 ModelScope）。
"""
from functools import lru_cache
from typing import Any

from app.core.config import settings


@lru_cache(maxsize=1)
def get_reranker():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(settings.rerank_model)


def rerank(query: str, docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按 (query, content) 相关性重排，返回新顺序。docs 需含 content 键。"""
    if len(docs) <= 1:
        return docs
    pairs = [(query, d["content"]) for d in docs]
    scores = get_reranker().predict(pairs)
    ranked = sorted(zip(docs, scores), key=lambda x: x[1], reverse=True)
    return [d for d, _ in ranked]
