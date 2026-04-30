from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import IngredientItem
from app.graphs.nodes.vision import VisionNode
from app.graphs.state import OrchestratorState


@pytest.mark.asyncio
async def test_vision_node_extracts_dish_name_and_ingredients() -> None:
    llm = MagicMock()
    llm.identify_dish_and_ingredients = AsyncMock(
        return_value=(
            "Butter Chicken",
            [IngredientItem(name="chicken", qty_text="500g")],
        )
    )
    node = VisionNode(llm=llm)
    state: OrchestratorState = {
        "image_bytes": b"\xff\xd8\xff",
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert out["dish_name"] == "Butter Chicken"
    assert out["ingredients"][0].name == "chicken"
    llm.identify_dish_and_ingredients.assert_awaited_once_with(b"\xff\xd8\xff")
