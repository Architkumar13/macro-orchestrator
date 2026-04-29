from typing import Any

from app.domain.types import (
    MenuItem,
    OrderResult,
    Product,
    ProposedCartItem,
    Restaurant,
)


class SwiggyMCPClient:
    """Stub for the real Swiggy Builders Club MCP integration.

    Wires `mcp.swiggy.com/{food,im}` once Builders Club access is granted.
    """

    name = "swiggy"

    def __init__(self) -> None:
        self._err = NotImplementedError(
            "Swiggy MCP requires Builders Club access; set MCP_PROVIDER=mock for now"
        )

    async def search_restaurants(
        self, *, location: str, query: str
    ) -> list[Restaurant]:
        raise self._err

    async def list_menu(self, restaurant_id: str) -> list[MenuItem]:
        raise self._err

    async def place_food_order(
        self, *, restaurant_id: str, items: list[dict[str, Any]]
    ) -> OrderResult:
        raise self._err

    async def search_instamart(self, query: str) -> list[Product]:
        raise self._err

    async def place_im_order(self, items: list[ProposedCartItem]) -> OrderResult:
        raise self._err
