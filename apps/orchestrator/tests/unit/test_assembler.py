from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import MealCandidate, MenuItem, RecipeIngredient, RecipeVariation
from app.graphs.nodes.assembler import Assembler
from app.graphs.state import OrchestratorState
from app.integrations.nutrition import NutritionResult


def _recipe(*ings: tuple[str, float, str]) -> RecipeVariation:
    return RecipeVariation(
        kind="classic_ghar", title="t", summary="s", time_min=1, instructions=["x"],
        ingredients=[RecipeIngredient(name=n, qty_value=v, qty_unit=u) for n, v, u in ings],
    )


def _nutrition_never_called() -> MagicMock:
    m = MagicMock()
    m.estimate = AsyncMock(side_effect=AssertionError("nutrition.estimate must not be called"))
    return m


@pytest.mark.asyncio
async def test_assembler_marks_ingredients_in_pantry_case_insensitive() -> None:
    item1 = MagicMock()
    item1.name = "Onion"
    item1.qty = 2
    item2 = MagicMock()
    item2.name = "garlic"
    item2.qty = 1
    inventory = MagicMock()
    inventory.list_pantry = AsyncMock(return_value=[item1, item2])
    runs_repo = MagicMock()
    runs_repo.set_results = AsyncMock()

    node = Assembler(
        inventory=inventory,
        nutrition=_nutrition_never_called(),
        runs_repo=runs_repo,
    )
    recipe = _recipe(("onion", 2, "medium"), ("paneer", 200, "g"))
    state: OrchestratorState = {
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "Paneer Curry",
        "recipes": [recipe],
        "order_candidates": [],
    }
    out = await node(state)
    onion_ing = out["recipes"][0].ingredients[0]
    paneer_ing = out["recipes"][0].ingredients[1]
    assert onion_ing.in_pantry is True
    assert paneer_ing.in_pantry is False
    inventory.list_pantry.assert_awaited_once_with(user_id="u1", clerk_jwt="fake.jwt")
    runs_repo.set_results.assert_awaited_once()


@pytest.mark.asyncio
async def test_assembler_skips_pantry_items_with_zero_qty() -> None:
    item = MagicMock()
    item.name = "onion"
    item.qty = 0
    inventory = MagicMock()
    inventory.list_pantry = AsyncMock(return_value=[item])
    runs_repo = MagicMock()
    runs_repo.set_results = AsyncMock()

    node = Assembler(
        inventory=inventory,
        nutrition=_nutrition_never_called(),
        runs_repo=runs_repo,
    )
    recipe = _recipe(("onion", 1, "x"))
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "X", "recipes": [recipe], "order_candidates": [],
    })
    assert out["recipes"][0].ingredients[0].in_pantry is False


@pytest.mark.asyncio
async def test_assembler_estimates_macros_for_each_restaurant_candidate() -> None:
    inv = MagicMock()
    inv.list_pantry = AsyncMock(return_value=[])
    nut = MagicMock()
    nut.estimate = AsyncMock(return_value=NutritionResult(
        protein_g=32, calories=520, carbs_g=40, fat_g=18, raw={},
    ))
    runs = MagicMock()
    runs.set_results = AsyncMock()

    node = Assembler(inventory=inv, nutrition=nut, runs_repo=runs)
    candidate = MealCandidate(
        restaurant_id="r1", restaurant_name="R",
        item=MenuItem(id="i", restaurant_id="r1", name="x",
                      description="500g chicken", price_inr=320),
    )
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "x", "recipes": [], "order_candidates": [candidate],
    })
    assert out["order_candidates"][0].estimated_protein_g == 32
    assert out["order_candidates"][0].estimated_calories == 520
    nut.estimate.assert_awaited_once_with("500g chicken")


@pytest.mark.asyncio
async def test_assembler_swallows_nutrition_failure_and_leaves_macros_none() -> None:
    inv = MagicMock()
    inv.list_pantry = AsyncMock(return_value=[])
    nut = MagicMock()
    nut.estimate = AsyncMock(side_effect=RuntimeError("LLM down"))
    runs = MagicMock()
    runs.set_results = AsyncMock()

    node = Assembler(inventory=inv, nutrition=nut, runs_repo=runs)
    candidate = MealCandidate(
        restaurant_id="r1", restaurant_name="R",
        item=MenuItem(id="i", restaurant_id="r1", name="x",
                      description="rice bowl", price_inr=200),
    )
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "x", "recipes": [], "order_candidates": [candidate],
    })
    assert out["order_candidates"][0].estimated_protein_g is None
    assert out["order_candidates"][0].estimated_calories is None
    runs.set_results.assert_awaited_once()  # persistence still happens
