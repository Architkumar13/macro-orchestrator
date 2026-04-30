from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import MenuItem, Restaurant
from app.graphs.nodes.meal_fetcher import MealFetcher
from app.graphs.state import OrchestratorState


@pytest.mark.asyncio
async def test_fetcher_collects_candidates_from_top_n_restaurants() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(
        return_value=[
            Restaurant(
                id=f"r{i}",
                name=f"R{i}",
                cuisine=["X"],
                location="L",
                rating=4.0,
                delivery_eta_min=30,
            )
            for i in range(5)
        ]
    )

    async def menu(rid: str) -> list[MenuItem]:
        return [
            MenuItem(
                id=f"{rid}_m1",
                restaurant_id=rid,
                name="Item",
                description="500g chicken breast meal",
                price_inr=300,
            )
        ]

    mcp.list_menu = AsyncMock(side_effect=menu)

    node = MealFetcher(mcp=mcp, max_restaurants=3)
    out = await node(
        {"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync"}
    )
    assert len(out["candidate_meals"]) == 3
    assert {c.restaurant_id for c in out["candidate_meals"]} == {"r0", "r1", "r2"}


@pytest.mark.asyncio
async def test_meal_fetcher_accepts_custom_query() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[])
    node = MealFetcher(mcp=mcp, query="biryani")
    state: OrchestratorState = {
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
    }
    await node(state)
    mcp.search_restaurants.assert_awaited_once_with(
        location="Vashi, Navi Mumbai", query="biryani"
    )
