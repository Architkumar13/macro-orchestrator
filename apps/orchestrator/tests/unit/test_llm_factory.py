from collections.abc import Iterator

import pytest

from app.core.config import get_settings
from app.llm.factory import get_llm_provider


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    get_llm_provider.cache_clear()
    yield
    get_settings.cache_clear()
    get_llm_provider.cache_clear()


def test_factory_returns_anthropic_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    p = get_llm_provider()
    assert p.name == "anthropic"


def test_factory_overrides_via_arg(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    p = get_llm_provider(override="openai")
    assert p.name == "openai"


def test_factory_returns_gemini_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    p = get_llm_provider()
    assert p.name == "gemini"


def test_factory_raises_when_anthropic_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    # Set to empty string so pydantic-settings sees it and overrides the .env file value.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        get_llm_provider()


def test_factory_raises_when_gemini_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    # Set to empty string so pydantic-settings sees it and overrides the .env file value.
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        get_llm_provider()


def test_factory_raises_when_openai_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    # Set to empty string so pydantic-settings sees it and overrides the .env file value.
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        get_llm_provider()


def test_factory_raises_on_unknown_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    # Use override= so the "bogus" value bypasses the Literal-constrained Settings.llm_provider
    # field; the factory must still raise ValueError for any unrecognised name.
    with pytest.raises(ValueError, match="unknown LLM provider"):
        get_llm_provider(override="bogus")
