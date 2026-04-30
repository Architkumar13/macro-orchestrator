from datetime import datetime

import pytest
from pydantic import ValidationError

from app.domain.types import GoalsDoc, MealCandidate, MenuItem


def test_goals_default_updated_at():
    g = GoalsDoc(user_id="u1", protein_g=160, calories_max=2000)
    assert isinstance(g.updated_at, datetime)


def test_meal_candidate_constructable():
    item = MenuItem(
        id="i1", restaurant_id="r1", name="Test", description="d", price_inr=100
    )
    m = MealCandidate(restaurant_id="r1", restaurant_name="R", item=item)
    assert m.nutrition_unverified is False


def test_recipe_variation_validates_kind() -> None:
    from app.domain.types import RecipeIngredient, RecipeVariation
    rv = RecipeVariation(
        kind="classic_ghar",
        title="Classic Ghar-Style",
        summary="Slow-cooked at home",
        time_min=40,
        instructions=["sauté onions", "add tomato"],
        ingredients=[RecipeIngredient(name="onion", qty_value=2, qty_unit="medium")],
    )
    assert rv.kind == "classic_ghar"
    with pytest.raises(ValidationError):
        RecipeVariation(
            kind="not_a_kind",  # type: ignore[arg-type]
            title="x", summary="x", time_min=1, instructions=[], ingredients=[],
        )


def test_recipe_bundle_requires_classic_ghar() -> None:
    from app.domain.types import RecipeBundle, RecipeIngredient, RecipeVariation
    classic = RecipeVariation(
        kind="classic_ghar", title="t", summary="s", time_min=1,
        instructions=["x"], ingredients=[RecipeIngredient(name="onion", qty_value=1, qty_unit="x")],
    )
    bundle = RecipeBundle(dish_name="Butter Chicken", variations=[classic])
    assert bundle.variations[0].kind == "classic_ghar"
    with pytest.raises(ValidationError, match="classic_ghar"):
        RecipeBundle(dish_name="x", variations=[])
