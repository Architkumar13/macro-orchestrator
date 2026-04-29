from app.core.config import Settings


def test_settings_loads_required_fields():
    s = Settings()  # type: ignore[call-arg]
    assert s.mongodb_uri.startswith("mongodb://")
    assert s.llm_provider in ("anthropic", "gemini", "openai")
    assert s.mcp_provider == "mock"
