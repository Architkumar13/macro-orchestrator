from functools import lru_cache

from app.core.config import get_settings
from app.mcp.client import MCPCommerceClient


@lru_cache(maxsize=4)
def get_mcp_client(override: str | None = None) -> MCPCommerceClient:
    settings = get_settings()
    name = override or settings.mcp_provider
    if name == "mock":
        from app.mcp.mock import MockMCPClient

        return MockMCPClient()
    if name == "swiggy":
        from app.mcp.swiggy import SwiggyMCPClient

        return SwiggyMCPClient()
    raise ValueError(f"unknown MCP_PROVIDER: {name}")
