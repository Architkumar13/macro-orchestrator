from functools import lru_cache

from app.core.config import get_settings
from app.llm.provider import LLMProvider


@lru_cache(maxsize=8)
def get_llm_provider(override: str | None = None) -> LLMProvider:
    settings = get_settings()
    name = override or settings.llm_provider
    if name == "anthropic":
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY not configured")
        from app.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(api_key=settings.anthropic_api_key)
    if name == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY not configured")
        from app.llm.gemini_provider import GeminiProvider

        return GeminiProvider(api_key=settings.gemini_api_key)
    if name == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY not configured")
        from app.llm.openai_provider import OpenAIProvider

        return OpenAIProvider(api_key=settings.openai_api_key)
    raise ValueError(f"unknown LLM provider: {name}")
