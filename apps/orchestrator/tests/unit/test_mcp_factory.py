from collections.abc import Iterator

import pytest

from app.core.config import get_settings
from app.mcp.factory import get_mcp_client


@pytest.fixture(autouse=True)
def _clear_caches() -> Iterator[None]:
    get_settings.cache_clear()
    get_mcp_client.cache_clear()
    yield
    get_settings.cache_clear()
    get_mcp_client.cache_clear()


def test_factory_returns_mock_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_PROVIDER", "mock")
    assert get_mcp_client().name == "mock"


def test_factory_returns_swiggy_via_override() -> None:
    client = get_mcp_client(override="swiggy")
    assert client.name == "swiggy"


def test_factory_returns_swiggy_via_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_PROVIDER", "swiggy")
    assert get_mcp_client().name == "swiggy"


@pytest.mark.asyncio
async def test_swiggy_stub_raises_not_implemented() -> None:
    client = get_mcp_client(override="swiggy")
    with pytest.raises(NotImplementedError):
        await client.search_restaurants(location="Mumbai", query="biryani")


def test_factory_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="unknown MCP_PROVIDER"):
        get_mcp_client(override="bogus")
