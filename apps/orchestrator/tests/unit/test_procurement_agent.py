from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import IngredientItem, Product
from app.graphs.nodes.procurement_agent import ProcurementAgent


def _product(sid: str, name: str) -> Product:
    return Product(id=sid, name=name, category="x", brand=None, unit="200g",
                   price_inr=100, thumbnail_url=None)


@pytest.mark.asyncio
async def test_procurement_matches_each_ingredient_to_a_sku() -> None:
    mcp = MagicMock()
    async def search(q: str) -> list[Product]:
        return [
            _product(f"sku_{q}_1", f"{q} brand A"),
            _product(f"sku_{q}_2", f"{q} brand B"),
        ]
    mcp.search_instamart = AsyncMock(side_effect=search)
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"chosen_index": 0, "qty": 1})

    node = ProcurementAgent(mcp=mcp, llm=llm)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "extracted_ingredients": [
            IngredientItem(name="paneer", qty_text="200g", confidence=0.9),
            IngredientItem(name="lettuce", qty_text="1 head", confidence=0.8),
        ],
    })
    assert len(out["matched_skus"]) == 2
    assert out["matched_skus"][0].sku_id == "sku_paneer_1"


@pytest.mark.asyncio
async def test_procurement_skips_ingredient_with_no_results() -> None:
    mcp = MagicMock()
    mcp.search_instamart = AsyncMock(return_value=[])
    llm = MagicMock()

    node = ProcurementAgent(mcp=mcp, llm=llm)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "extracted_ingredients": [
            IngredientItem(name="unobtanium", qty_text="1", confidence=0.3),
        ],
    })
    assert out["matched_skus"] == []


@pytest.mark.asyncio
async def test_procurement_falls_back_when_llm_output_malformed() -> None:
    mcp = MagicMock()
    mcp.search_instamart = AsyncMock(return_value=[
        _product("sku_a", "A"),
        _product("sku_b", "B"),
    ])
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"rationale": "oops"})

    node = ProcurementAgent(mcp=mcp, llm=llm)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "extracted_ingredients": [
            IngredientItem(name="paneer", qty_text="200g", confidence=0.9),
        ],
    })
    assert len(out["matched_skus"]) == 1
    assert out["matched_skus"][0].sku_id == "sku_a"
    assert out["matched_skus"][0].qty == 1
