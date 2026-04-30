from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import RecipeBundle, RecipeIngredient, RecipeVariation
from app.graphs.nodes.recipe_generator import RecipeGenerator
from app.graphs.state import OrchestratorState


def _classic(name: str = "Butter Chicken") -> RecipeVariation:
    return RecipeVariation(
        kind="classic_ghar", title="Classic", summary="Home-style", time_min=40,
        instructions=["x"],
        ingredients=[RecipeIngredient(name="chicken", qty_value=500, qty_unit="g")],
    )


@pytest.mark.asyncio
async def test_recipe_generator_uses_cache_hit() -> None:
    cache = MagicMock()
    cache.get = AsyncMock(
        return_value=RecipeBundle(dish_name="Butter Chicken", variations=[_classic()])
    )
    cache.set = AsyncMock()
    llm = MagicMock()
    llm.chat_json = AsyncMock()
    node = RecipeGenerator(llm=llm, cache=cache)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken", "ingredients": [],
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert len(out["recipes"]) == 1
    llm.chat_json.assert_not_awaited()
    cache.set.assert_not_awaited()


@pytest.mark.asyncio
async def test_recipe_generator_calls_llm_on_cache_miss_and_writes_through() -> None:
    cache = MagicMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock()
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={
        "dish_name": "Butter Chicken",
        "variations": [{
            "kind": "classic_ghar", "title": "Classic", "summary": "s",
            "time_min": 40, "instructions": ["x"],
            "ingredients": [{"name": "chicken", "qty_value": 500, "qty_unit": "g"}],
        }],
    })
    node = RecipeGenerator(llm=llm, cache=cache)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken", "ingredients": [],
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert len(out["recipes"]) == 1
    llm.chat_json.assert_awaited_once()
    cache.set.assert_awaited_once()
