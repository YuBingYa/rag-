"""流式问答接口（SSE）。"""
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_limited_user
from app.models.user import User
from app.schemas.chat import ChatRequest
from app.services import chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
async def chat(data: ChatRequest, user: User = Depends(get_limited_user)):
    async def event_stream():
        async for event in chat_service.stream_chat(
            data.question,
            user_id=user.id,
            conversation_id=data.conversation_id,
            provider=data.provider,
            course_filter=data.course_filter,
            review_mode=data.review_mode,
        ):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 关闭 nginx 缓冲，保证逐字流式
        },
    )
