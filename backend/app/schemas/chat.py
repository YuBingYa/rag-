from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    """回答中 [n] 编号对应的知识库片段来源。"""

    index: int
    chunk_id: int
    document_title: str
    page: int | None = None
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = None  # 为空则自动新建会话
    provider: str | None = None         # 为空则用默认 LLM 提供方
    course_filter: str | None = None    # 为空则不限课程，只检索对应课程的 chunk
    review_mode: str = "default"        # default | summary | recite | quiz


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=100)


class ConversationRename(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    provider: str | None = None
    citations: list[Citation] = []
    created_at: datetime
