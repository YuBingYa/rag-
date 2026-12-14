"""本地向量化模型（BGE，需 sentence-transformers + langchain-huggingface）。"""
import os
from functools import lru_cache

from app.core.config import settings


@lru_cache(maxsize=1)
def get_embeddings():
    """返回全局共享的 HuggingFaceEmbeddings 实例（首次调用才加载模型）。

    需要先安装依赖：pip install -r requirements-rag.txt
    模型默认从 hf-mirror.com 镜像下载（国内可直连）。
    """
    os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": settings.embedding_device},
        encode_kwargs={"normalize_embeddings": True},
    )
