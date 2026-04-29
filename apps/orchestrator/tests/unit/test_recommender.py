from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import MealCandidate, MenuItem
from app.graphs.nodes.recommender import Recommender


def _c(name: str, protein: float | None = 30) -> MealCandidate:
    return MealCandidate(
        restaurant_id=f"r_{name}",
        restaurant_name=name,
        item=MenuItem(
            id=f"i_{name}",
            restaurant_id=f"r_{name}",
            name=name,
            description="d",
            price_inr=300,
        ),
        estimated_protein_g=protein,
        estimated_calories=500,
    )


@pytest.mark.asyncio
async def test_recommender_picks_meal_and_writes_proposed_order() -> None:
    llm = MagicMock()
    llm.chat_json = AsyncMock(
        return_value={
            "chosen_index": 1,
            "rationale": "Highest protein-to-calorie ratio.",
        }
    )
    proposed_repo = MagicMock()
    proposed_repo.create = AsyncMock(return_value="proposed_abc")
    runs_repo = MagicMock()
    runs_repo.set_status = AsyncMock()

    node = Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo)
    out = await node(
        {
            "user_id": "u1",
            "run_id": "r1",
            "graph_type": "daily_sync",
            "validated_meals": [_c("A", 25), _c("B", 38)],
        }
    )
    assert out["recommended_meal"].restaurant_name == "B"
    assert out["proposed_order_id"] == "proposed_abc"
    assert out["hitl_status"] == "awaiting"
    runs_repo.set_status.assert_awaited_once_with("r1", "awaiting_hitl")


@pytest.mark.asyncio
async def test_recommender_errors_when_no_validated_meals() -> None:
    llm = MagicMock()
    proposed_repo = MagicMock()
    runs_repo = MagicMock()
    node = Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo)
    out = await node(
        {
            "user_id": "u1",
            "run_id": "r1",
            "graph_type": "daily_sync",
            "validated_meals": [],
        }
    )
    assert out["error"] == "no_meals_match"


@pytest.mark.asyncio
async def test_recommender_falls_back_to_first_meal_on_malformed_llm_output() -> None:
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"rationale": "no index returned"})
    proposed_repo = MagicMock()
    proposed_repo.create = AsyncMock(return_value="proposed_xyz")
    runs_repo = MagicMock()
    runs_repo.set_status = AsyncMock()

    node = Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo)
    out = await node(
        {
            "user_id": "u1",
            "run_id": "r1",
            "graph_type": "daily_sync",
            "validated_meals": [_c("A", 25), _c("B", 38)],
        }
    )
    assert out["recommended_meal"].restaurant_name == "A"
    assert out["proposed_order_id"] == "proposed_xyz"
