from typing import Any

from pydantic import BaseModel

from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


class SkuResolution(BaseModel):
    sku_id: str
    qty: int


_RESOLVE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sku_id": {"type": "string"},
        "qty": {"type": "integer", "minimum": 1},
    },
    "required": ["sku_id", "qty"],
    "additionalProperties": False,
}


class SkuResolver:
    """Maps a recipe ingredient (free-text name + qty) to the best-fit Instamart SKU.

    Extracted from app.graphs.nodes.procurement_agent so cart-route handlers can
    use it directly without going through the graph.
    """

    def __init__(self, *, llm: LLMProvider, mcp: MCPCommerceClient) -> None:
        self._llm = llm
        self._mcp = mcp

    async def resolve(
        self, *, ingredient_text: str, desired_qty_value: float, qty_unit: str
    ) -> SkuResolution | None:
        candidates = await self._mcp.search_instamart(ingredient_text)
        if not candidates:
            return None
        top = candidates[:10]
        sku_lines = "\n".join(
            f"- {s.id} | {s.name} | {s.unit} | INR {s.price_inr}"
            f" | brand={s.brand or 'unknown'}"
            for s in top
        )
        raw = await self._llm.chat_json(
            system=(
                "You are a grocery shopper. Pick the best-fit SKU from the candidate "
                "list for the requested ingredient and quantity. Return its sku_id and "
                "the integer number of packs needed. Round up if the recipe needs more "
                "than one pack."
            ),
            user=(
                f"Ingredient: {ingredient_text}\n"
                f"Recipe needs: {desired_qty_value} {qty_unit}\n\n"
                f"Candidates:\n{sku_lines}"
            ),
            schema=_RESOLVE_SCHEMA,
        )
        return SkuResolution(**raw)
