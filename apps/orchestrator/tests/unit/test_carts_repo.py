import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.carts_repo import CartsRepo
from app.domain.types import FoodCart, FoodCartLine, GroceryCart, GroceryCartLine


@pytest.mark.asyncio
async def test_food_cart_get_returns_empty_when_missing() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = CartsRepo(db)
    cart = await repo.get_food("u1")
    assert cart.user_id == "u1"
    assert cart.lines == []
    assert cart.total_inr == 0
    assert cart.restaurant_id is None


@pytest.mark.asyncio
async def test_food_cart_save_then_get_round_trips() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = CartsRepo(db)
    cart = FoodCart(
        user_id="u1", restaurant_id="r1",
        lines=[FoodCartLine(item_id="i1", name="Biryani", qty=1, price_inr=300)],
        total_inr=300,
    )
    await repo.save_food(cart)
    out = await repo.get_food("u1")
    assert out.restaurant_id == "r1"
    assert out.lines[0].item_id == "i1"


@pytest.mark.asyncio
async def test_grocery_cart_save_then_get_round_trips() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = CartsRepo(db)
    cart = GroceryCart(
        user_id="u1",
        lines=[GroceryCartLine(sku_id="s1", name="Onion", qty=2, price_inr=40)],
        total_inr=80,
    )
    await repo.save_grocery(cart)
    out = await repo.get_grocery("u1")
    assert out.lines[0].sku_id == "s1"


@pytest.mark.asyncio
async def test_food_cart_clear_resets_lines_and_restaurant() -> None:
    db = AsyncMongoMockClient()["test"]
    repo = CartsRepo(db)
    await repo.save_food(FoodCart(
        user_id="u1", restaurant_id="r1",
        lines=[FoodCartLine(item_id="i1", name="x", qty=1, price_inr=100)],
        total_inr=100,
    ))
    await repo.clear_food("u1")
    out = await repo.get_food("u1")
    assert out.lines == []
    assert out.restaurant_id is None
