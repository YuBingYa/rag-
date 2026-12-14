"""全局配置：从 .env / 环境变量读取，一套配置切换多个 LLM 提供方。"""
import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 应用
    app_name: str = "课程知识库问答系统"
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 120
    refresh_token_expire_days: int = 7

    # 数据库
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "rag"
    postgres_password: str = "rag_password"
    postgres_db: str = "rag_kb"

    # 数据库连接串覆盖：设置后直接使用（如 sqlite+aiosqlite:///./rag.db），留空则用 PostgreSQL
    database_url: str = ""

    # 前端静态托管（无 Docker 单进程部署：后端直接托管 frontend/dist）
    serve_frontend: bool = True

    # 向量库后端：chroma（默认，两端通用）；pgvector 留待 Linux 上线阶段补充
    vector_db: str = "chroma"
    chroma_collection: str = "course_kb"
    chroma_persist_dir: str = "./chroma_db"

    # LLM：默认提供方
    default_llm_provider: str = "deepseek"

    # DeepSeek（Anthropic 兼容接口）
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/anthropic"
    deepseek_model: str = "deepseek-v4-pro"

    # 通义千问 Qwen
    qwen_api_key: str = ""
    qwen_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_model: str = "qwen-plus"

    # 智谱 GLM
    glm_api_key: str = ""
    glm_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    glm_model: str = "glm-4-flash"

    # Embedding / Rerank
    # bge-small-zh-v1.5：95MB，国内可直连下载；如需更强效果可换 bge-m3（约 2.2GB，建议走 ModelScope）
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    embedding_device: str = "cpu"
    rerank_model: str = "BAAI/bge-reranker-v2-m3"

    # RAG 问答链路
    retrieval_top_k: int = 6      # 混合检索最终返回给 LLM 的片段数
    rerank_enabled: bool = False  # bge-reranker 需额外下载大模型，默认关闭（RRF 融合已够用）
    history_window: int = 6       # 送入 LLM 的最近历史消息条数（多轮上下文）

    # 性能优化（M4）
    retrieval_cache_ttl: int = 600    # 检索结果缓存 TTL（秒）
    retrieval_cache_size: int = 512   # 检索缓存条目上限（LRU）
    rate_limit_per_minute: int = 30   # 每用户每分钟问答请求上限
    db_pool_size: int = 5             # Postgres 连接池大小（仅生产 Postgres 生效）
    db_max_overflow: int = 10
    log_level: str = "INFO"

    # HuggingFace 模型下载镜像（国内用 hf-mirror 直连）
    hf_endpoint: str = "https://hf-mirror.com"

    @property
    def effective_database_url(self) -> str:
        """应用运行时使用的连接串；优先用 database_url 覆盖，否则用 PostgreSQL。"""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        """同步驱动连接串（迁移 / 脚本使用）。"""
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()


# 尽早设置 HuggingFace 镜像端点：huggingface_hub 在 import 时读取 HF_ENDPOINT 并缓存，
# 若等到使用 embedding 时才设置，端点可能已被固定为 huggingface.co（国内无法访问）。
os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
os.environ.setdefault("HF_HUB_ENDPOINT", settings.hf_endpoint)
