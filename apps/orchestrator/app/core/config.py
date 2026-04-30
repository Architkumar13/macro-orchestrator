from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT_ENV = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_REPO_ROOT_ENV), extra="ignore")

    # Mongo
    mongodb_uri: str
    mongodb_db: str = "macro_orchestrator"

    # Clerk
    clerk_jwks_url: str

    # LLM (also used for nutrition estimation — no third-party nutrition API)
    llm_provider: Literal["anthropic", "gemini", "openai"] = "anthropic"
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    openai_api_key: str | None = None

    # Resend
    resend_api_key: str
    resend_from_email: str

    # Inter-service
    inventory_webhook_secret: str

    # MCP
    mcp_provider: Literal["mock", "swiggy"] = "mock"

    # URLs
    web_url: str = "http://localhost:3000"
    inventory_base_url: str = "http://localhost:8080"

    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
