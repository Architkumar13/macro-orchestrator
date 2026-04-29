from typing import Any

from app.domain.types import ProposedCartItem
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient

PICK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "chosen_index": {"type": "integer"},
        "qty": {"type": "integer", "minimum": 1, "maximum": 5},
    },
    "required": ["chosen_index", "qty"],
    "additionalProperties": False,
}


def _parse_index(pick: dict[str, Any]) -> int:
    try:
        return int(pick["chosen_index"])
    except (KeyError, TypeError, ValueError):
        return 0


def _parse_qty(pick: dict[str, Any]) -> int:
    try:
        return int(pick["qty"])
    except (KeyError, TypeError, ValueError):
        return 1


class ProcurementAgent:
    def __init__(self, *, mcp: MCPCommerceClient, llm: LLMProvider) -> None:
        self._mcp = mcp
        self._llm = llm

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        matched: list[ProposedCartItem] = []
        for ing in state.get("extracted_ingredients", []):
            candidates = await self._mcp.search_instamart(ing.name)
            if not candidates:
                continue
            top = candidates[:5]
            choices = "\n".join(
                f"[{i}] {c.name} ({c.unit}, INR {c.price_inr}, brand={c.brand})"
                for i, c in enumerate(top)
            )
            pick = await self._llm.chat_json(
                system="You are a grocery shopper. Given an ingredient + qty hint "
                       "and a list of candidate SKUs, pick the best match and "
                       "qty. Output JSON.",
                user=f"Ingredient: {ing.name} ({ing.qty_text})\nOptions:\n{choices}",
                schema=PICK_SCHEMA,
            )
            idx = max(0, min(_parse_index(pick), len(top) - 1))
            chosen = top[idx]
            qty = max(1, min(_parse_qty(pick), 5))
            matched.append(ProposedCartItem(
                sku_id=chosen.id,
                name=chosen.name,
                qty=qty,
                price_inr=chosen.price_inr,
                thumbnail_url=chosen.thumbnail_url,
            ))
        return {**state, "matched_skus": matched}
