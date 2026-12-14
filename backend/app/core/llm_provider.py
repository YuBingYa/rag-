"""LLM 提供方注册表与工厂。

支持两类接口：
- anthropic：DeepSeek 的 Anthropic 兼容接口（langchain_anthropic.ChatAnthropic）
- openai：Qwen / GLM 的 OpenAI 兼容接口（langchain_openai.ChatOpenAI）
"""
from typing import Any, Optional

from app.core.config import settings

# id -> 展示名 / 配置字段前缀 / 接口类型
PROVIDERS: dict[str, dict[str, str]] = {
    "deepseek": {"label": "DeepSeek", "prefix": "deepseek", "type": "anthropic"},
    "qwen": {"label": "通义千问 Qwen", "prefix": "qwen", "type": "openai"},
    "glm": {"label": "智谱 GLM", "prefix": "glm", "type": "openai"},
}


def _provider_config(provider: str) -> dict[str, str]:
    prefix = PROVIDERS[provider]["prefix"]
    return {
        "api_key": getattr(settings, f"{prefix}_api_key"),
        "base_url": getattr(settings, f"{prefix}_base_url"),
        "model": getattr(settings, f"{prefix}_model"),
    }


def get_llm(
    provider: Optional[str] = None,
    *,
    temperature: float = 0.2,
    streaming: bool = True,
):
    """按提供方 id 返回对应 LLM 实例（默认用 DEFAULT_LLM_PROVIDER）。"""
    name = (provider or settings.default_llm_provider).strip().lower()
    if name not in PROVIDERS:
        raise ValueError(f"未知的 LLM 提供方: {name}")

    cfg = _provider_config(name)
    if not cfg["api_key"]:
        raise ValueError(f"提供方「{name}」未配置 API Key，请在 .env 中填写对应 *_API_KEY")

    if PROVIDERS[name]["type"] == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=cfg["model"],
            anthropic_api_key=cfg["api_key"],
            anthropic_api_url=cfg["base_url"],
            temperature=temperature,
            max_tokens=4096,
            streaming=streaming,
            thinking={"type": "disabled"},  # 关闭思考：更快更省，content 变为纯文本
        )

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=cfg["model"],
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        temperature=temperature,
        streaming=streaming,
    )


def list_providers() -> list[dict[str, Any]]:
    """返回前端切换下拉框所需数据。available=False 表示未配置 key，前端应禁用。"""
    return [
        {
            "id": pid,
            "label": meta["label"],
            "model": _provider_config(pid)["model"],
            "available": bool(_provider_config(pid)["api_key"]),
        }
        for pid, meta in PROVIDERS.items()
    ]
