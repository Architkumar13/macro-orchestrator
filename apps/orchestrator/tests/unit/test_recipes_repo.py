import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.recipes_repo import RecipesRepo
from app.domain.types import RecipeBundle, RecipeIngredient, RecipeVariation


def _bundle() -> RecipeBundle:
    return RecipeBundle(dish_name="Butter Chicken", variations=[
        RecipeVariation(
            kind="classic_ghar", title="t", summary="s", time_min=1,
            instructions=["x"],
            ingredients=[RecipeIngredient(name="x", qty_value=1, qty_unit="x")],
        ),
    ])


@pytest.mark.asyncio
async def test_recipes_repo_set_then_get_returns_bundle() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = RecipesRepo(db)
    await repo.set("Butter Chicken", _bundle())
    out = await repo.get("Butter Chicken")
    assert out is not None
    assert out.dish_name == "Butter Chicken"


@pytest.mark.asyncio
async def test_recipes_repo_get_normalizes_dish_name() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = RecipesRepo(db)
    await repo.set("  Butter Chicken  ", _bundle())
    out = await repo.get("butter chicken")
    assert out is not None  # case-insensitive + strip


@pytest.mark.asyncio
async def test_recipes_repo_returns_none_when_missing() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = RecipesRepo(db)
    assert await repo.get("Nonexistent") is None


@pytest.mark.asyncio
async def test_recipes_repo_set_replaces_on_second_write() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = RecipesRepo(db)
    first = RecipeBundle(dish_name="Butter Chicken", variations=[
        RecipeVariation(
            kind="classic_ghar", title="first", summary="s", time_min=1,
            instructions=["x"],
            ingredients=[RecipeIngredient(name="x", qty_value=1, qty_unit="x")],
        ),
    ])
    second = RecipeBundle(dish_name="Butter Chicken", variations=[
        RecipeVariation(
            kind="classic_ghar", title="second", summary="s", time_min=2,
            instructions=["y"],
            ingredients=[RecipeIngredient(name="y", qty_value=2, qty_unit="x")],
        ),
    ])
    await repo.set("Butter Chicken", first)
    await repo.set("Butter Chicken", second)
    out = await repo.get("Butter Chicken")
    assert out is not None
    assert out.variations[0].title == "second"
    # Verify no duplicate document was inserted
    assert await repo._coll.count_documents({}) == 1
