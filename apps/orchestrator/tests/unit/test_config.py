from app.core.config import get_settings


def test_get_settings_loads_required_fields():
    get_settings.cache_clear()
    s = get_settings()
    assert s.mongodb_uri.startswith("mongodb://")
    assert s.llm_provider in ("anthropic", "gemini", "openai")
    assert s.mcp_provider == "mock"
