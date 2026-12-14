import asyncio
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin, get_current_user
from app.core.paths import UPLOAD_DIR
from app.db.session import async_session_factory, get_db
from app.models.chunk import Chunk
from app.models.document import Document
from app.rag.loaders import ALLOWED_EXTS
from app.schemas.document import ChunkOut, DocumentOut
from app.services.document_service import delete_document, ingest_document

router = APIRouter(prefix="/api/documents", tags=["documents"])

_BACKGROUND = set()


@router.post("", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    course_name: str = Form(""),
    doc_type: str = Form(""),
    user=Depends(get_current_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(
            status_code=400, detail="不支持的文件类型，仅支持 PDF / Word / Markdown / 文本"
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / f"{uuid4().hex}{ext}"
    dest.write_bytes(await file.read())

    async with async_session_factory() as session:
        doc = Document(
            filename=file.filename or dest.name,
            title=Path(file.filename or "").stem,
            course_name=(course_name or "").strip(),
            doc_type=(doc_type or "").strip(),
            file_path=str(dest),
            status="processing",
            uploaded_by=user.id,
        )
        session.add(doc)
        await session.commit()
        await session.refresh(doc)

    task = asyncio.create_task(ingest_document(doc.id, str(dest), doc.course_name))
    _BACKGROUND.add(task)
    task.add_done_callback(_BACKGROUND.discard)
    return doc


@router.get("", response_model=list[DocumentOut])
async def list_documents(admin=Depends(get_current_admin)):
    async with async_session_factory() as session:
        docs = (
            await session.execute(select(Document).order_by(Document.id.desc()))
        ).scalars().all()
        return docs


@router.get("/mine", response_model=list[DocumentOut])
async def list_my_documents(user=Depends(get_current_user)):
    """当前登录用户上传的文档（供左侧「我的资料」列表使用）。"""
    async with async_session_factory() as session:
        docs = (
            await session.execute(
                select(Document)
                .where(Document.uploaded_by == user.id)
                .order_by(Document.id.desc())
            )
        ).scalars().all()
        return docs


@router.get("/{doc_id}/chunks", response_model=list[ChunkOut])
async def get_chunks(doc_id: int, admin=Depends(get_current_admin)):
    async with async_session_factory() as session:
        chunks = (
            await session.execute(
                select(Chunk)
                .where(Chunk.document_id == doc_id)
                .order_by(Chunk.chunk_index)
            )
        ).scalars().all()
        return chunks


@router.delete("/{doc_id}")
async def remove_document(
    doc_id: int,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除文档：管理员可删任意，普通用户只能删自己上传的。"""
    doc = await db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    if user.role != "admin" and doc.uploaded_by != user.id:
        raise HTTPException(status_code=403, detail="只能删除自己上传的文档")
    await delete_document(doc_id)
    return {"message": "删除成功"}


# 课程列表（供前端下拉使用，登录用户均可访问）
courses_router = APIRouter(prefix="/api/courses", tags=["courses"])


@courses_router.get("")
async def list_courses(user=Depends(get_current_user)):
    async with async_session_factory() as session:
        rows = (
            await session.execute(
                select(Document.course_name)
                .where(Document.course_name != "")
                .distinct()
                .order_by(Document.course_name)
            )
        ).scalars().all()
        return [r for r in rows if r]
