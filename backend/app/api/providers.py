from fastapi import APIRouter

from app.core.config import settings
from app.core.llm_provider import list_providers
from app.schemas.provider import ProvidersResponse

router = APIRouter(prefix="/api/llm", tags=["llm"])


@router.get("/providers", response_model=ProvidersResponse)
async def get_providers():
    """返回前端聊天框可切换的模型列表及默认值。"""
    return ProvidersResponse(
        providers=list_providers(),
        default=settings.default_llm_provider,
    )
