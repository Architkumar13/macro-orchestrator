from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import IngredientItem, MenuItem, Restaurant
from app.graphs.cook_or_order import build_cook_or_order_graph
from app.integrations.nutrition import NutritionResult


@pytest.mark.asyncio
async def test_cook_or_order_graph_runs_end_to_end_with_mocks() -> None:
    llm = MagicMock()
    llm.identify_dish_and_ingredients = AsyncMock(return_value=(
        "Butter Chicken",
        [IngredientItem(name="chicken", qty_text="500g")],
    ))
    llm.chat_json = AsyncMock(return_value={
        "dish_name": "Butter Chicken",
        "variations": [{
            "kind": "classic_ghar", "title": "Classic", "summary": "s",
            "time_min": 40, "instructions": ["x"],
            "ingredients": [{"name": "chicken", "qty_value": 500, "qty_unit": "g"}],
        }],
    })

    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(
            id="r1", name="Tandoor Hut", cuisine=["north_indian"],
            location="Vashi", rating=4.3, delivery_eta_min=30,
        ),
    ])
    mcp.list_menu = AsyncMock(return_value=[
        MenuItem(id="i1", restaurant_id="r1", name="Butter Chicken",
                 description="creamy", price_inr=320),
    ])

    cache = MagicMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock()

    inventory = MagicMock()
    inventory.list_pantry = AsyncMock(return_value=[])

    nutrition = MagicMock()
    nutrition.estimate = AsyncMock(return_value=NutritionResult(
        protein_g=32, calories=520, carbs_g=40, fat_g=18, raw={},
    ))

    runs_repo = MagicMock()
    runs_repo.set_results = AsyncMock()

    graph = build_cook_or_order_graph(
        llm=llm, mcp=mcp, recipes_repo=cache, inventory=inventory,
        nutrition=nutrition, runs_repo=runs_repo, checkpointer=None,
    )
    final = await graph.ainvoke(
        {
            "user_id": "u1",
            "run_id": "r1",
            "graph_type": "cook_or_order",
            "clerk_jwt": "fake.jwt",
            "image_bytes": b"\xff\xd8\xff",
        },
        config={"configurable": {"thread_id": "r1"}},
    )
    assert final["dish_name"] == "Butter Chicken"
    assert len(final["recipes"]) >= 1
    assert len(final["order_candidates"]) >= 1
    runs_repo.set_results.assert_awaited_once()
