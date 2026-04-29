from typing import Any, Protocol

from app.domain.types import (
    MenuItem,
    OrderResult,
    Product,
    ProposedCartItem,
    Restaurant,
)


class MCPCommerceClient(Protocol):
    name: str

    # === Food ===
    async def search_restaurants(
        self, *, location: str, query: str
    ) -> list[Restaurant]: ...
    async def list_menu(self, restaurant_id: str) -> list[MenuItem]: ...
    async def place_food_order(
        self, *, restaurant_id: str, items: list[dict[str, Any]]
    ) -> OrderResult: ...

    # === Instamart ===
    async def search_instamart(self, query: str) -> list[Product]: ...
    async def place_im_order(self, items: list[ProposedCartItem]) -> OrderResult: ...
