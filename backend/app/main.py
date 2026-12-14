import asyncio
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat, conversations, documents, providers, stats
from app.core.config import settings
from app.core.logging import logger, setup_logging
from app.core.paths import FRONTEND_DIST
from app.db.init_db import init_db


async def _warmup() -> None:
    """后台预热：提前加载 embedding / 向量库 / BM25，避免首个问题冷启动。"""
    try:
        from app.rag.bm25 import bm25
        from app.rag.embeddings import get_embeddings
        from app.rag.vectorstore import get_vectorstore

        # 1) embedding 模型（首次 embed 触发下载 + 加载，CPU 密集放线程池）
        await asyncio.to_thread(get_embeddings().embed_documents, ["预热"])
        # 2) 向量库集合
        get_vectorstore()
        # 3) BM25 关键词索引
        await bm25.search("预热", top_k=1)
        logger.info("warmup done: embedding + vectorstore + bm25 ready")
    except Exception as exc:  # noqa: BLE001
        logger.warning("warmup skipped: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level)
    await init_db()
    warmup_task = asyncio.create_task(_warmup())
    yield
    warmup_task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    # 静态资源请求不记业务日志，避免刷屏
    if request.url.path.startswith("/assets"):
        return await call_next(request)

    start = time.perf_counter()
    response = await call_next(request)
    logger.info(
        "request method=%s path=%s status=%d duration_ms=%.1f",
        request.method,
        request.url.path,
        response.status_code,
        (time.perf_counter() - start) * 1000,
    )
    return response


app.include_router(auth.router)
app.include_router(providers.router)
app.include_router(documents.router)
app.include_router(documents.courses_router)
app.include_router(conversations.router)
app.include_router(chat.router)
app.include_router(stats.router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.app_name}


# 无 Docker 单进程部署：前端 build 后由后端直接托管（访问 http://localhost:8000）
if settings.serve_frontend and FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
