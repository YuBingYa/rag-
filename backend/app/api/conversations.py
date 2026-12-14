"""会话管理：新建 / 列表 / 重命名 / 删除 / 历史消息（按用户隔离）。"""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import (
    Citation,
    ConversationCreate,
    ConversationOut,
    ConversationRename,
    MessageOut,
)

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _message_out(m: Message) -> MessageOut:
    citations: list[Citation] = []
    if m.citations_json:
        try:
            citations = [Citation(**c) for c in json.loads(m.citations_json)]
        except Exception:  # noqa: BLE001
            citations = []
    return MessageOut(
        id=m.id,
        role=m.role,
        content=m.content,
        provider=m.provider,
        citations=citations,
        created_at=m.created_at,
    )


def _conversation_out(conv: Conversation, message_count: int = 0) -> ConversationOut:
    return ConversationOut(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=message_count,
    )


async def _get_owned(
    conversation_id: int, user: User, db: AsyncSession
) -> Conversation:
    conv = await db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conv


@router.get("", response_model=list[ConversationOut])
async def list_conversations(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    count_sq = (
        select(Message.conversation_id, func.count(Message.id).label("cnt"))
        .group_by(Message.conversation_id)
        .subquery()
    )
    rows = (
        await db.execute(
            select(Conversation, func.coalesce(count_sq.c.cnt, 0))
            .outerjoin(count_sq, count_sq.c.conversation_id == Conversation.id)
            .where(Conversation.user_id == user.id)
            .order_by(Conversation.updated_at.desc())
        )
    ).all()
    return [_conversation_out(conv, cnt) for conv, cnt in rows]


@router.post("", response_model=ConversationOut)
async def create_conversation(
    data: ConversationCreate | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    title = (data.title.strip() if data and data.title else "") or "新会话"
    conv = Conversation(user_id=user.id, title=title)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return _conversation_out(conv)


@router.patch("/{conversation_id}", response_model=ConversationOut)
async def rename_conversation(
    conversation_id: int,
    data: ConversationRename,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await _get_owned(conversation_id, user, db)
    conv.title = data.title.strip() or conv.title
    await db.commit()
    await db.refresh(conv)
    return _conversation_out(conv)


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await _get_owned(conversation_id, user, db)
    await db.execute(delete(Message).where(Message.conversation_id == conversation_id))
    await db.delete(conv)
    await db.commit()
    return {"message": "删除成功"}


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(
    conversation_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_owned(conversation_id, user, db)
    msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        )
    ).scalars().all()
    return [_message_out(m) for m in msgs]
