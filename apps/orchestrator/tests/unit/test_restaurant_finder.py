from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import MenuItem, Restaurant
from app.graphs.nodes.restaurant_finder import RestaurantFinder
from app.graphs.state import OrchestratorState


@pytest.mark.asyncio
async def test_restaurant_finder_uses_dish_name_as_query() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(
            id="r1", name="Tandoor Hut", cuisine=["north_indian"],
            location="Vashi", rating=4.3, delivery_eta_min=30,
        ),
        Restaurant(
            id="r2", name="Curry Pot", cuisine=["north_indian"],
            location="Vashi", rating=4.0, delivery_eta_min=35,
        ),
    ])

    async def list_menu(rid: str) -> list[MenuItem]:
        return [
            MenuItem(
                id=f"{rid}_m1", restaurant_id=rid,
                name="Butter Chicken", description="creamy tomato",
                price_inr=320,
            ),
        ]

    mcp.list_menu = AsyncMock(side_effect=list_menu)
    node = RestaurantFinder(mcp=mcp, max_restaurants=3)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken",
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    mcp.search_restaurants.assert_awaited_once_with(
        location="Vashi, Navi Mumbai", query="Butter Chicken"
    )
    assert len(out["order_candidates"]) >= 1
    assert out["order_candidates"][0].item.name == "Butter Chicken"


@pytest.mark.asyncio
async def test_restaurant_finder_falls_back_to_first_menu_item_when_no_substring_match() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(
            id="r1", name="Generic Place", cuisine=["multi_cuisine"],
            location="Vashi", rating=4.0, delivery_eta_min=30,
        ),
    ])
    mcp.list_menu = AsyncMock(return_value=[
        MenuItem(id="m1", restaurant_id="r1", name="Pasta", description="cheesy", price_inr=200),
    ])
    node = RestaurantFinder(mcp=mcp, max_restaurants=1)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken",
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    # No menu item matches "Butter Chicken" — falls back to first item.
    assert len(out["order_candidates"]) == 1
    assert out["order_candidates"][0].item.name == "Pasta"


@pytest.mark.asyncio
async def test_restaurant_finder_returns_empty_when_no_restaurants_found() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[])
    mcp.list_menu = AsyncMock()
    node = RestaurantFinder(mcp=mcp, max_restaurants=3)
    state: OrchestratorState = {
        "dish_name": "Esoteric Dish",
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert out["order_candidates"] == []
    mcp.list_menu.assert_not_awaited()
