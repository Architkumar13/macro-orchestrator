from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import GoalsDoc, MacroSummary, MealCandidate, MenuItem
from app.graphs.nodes.nutrition_validator import NutritionValidator
from app.graphs.state import OrchestratorState
from app.integrations.nutrition import NutritionResult


def _candidate(name: str, desc: str) -> MealCandidate:
    return MealCandidate(
        restaurant_id="r1",
        restaurant_name="R",
        item=MenuItem(
            id="i",
            restaurant_id="r1",
            name=name,
            description=desc,
            price_inr=300,
        ),
    )


@pytest.mark.asyncio
async def test_validator_keeps_meals_above_protein_threshold() -> None:
    estimator = MagicMock()

    async def estimate(query: str) -> NutritionResult:
        if "chicken" in query:
            return NutritionResult(
                protein_g=40, calories=550, carbs_g=20, fat_g=15, raw={}
            )
        return NutritionResult(
            protein_g=10, calories=400, carbs_g=60, fat_g=8, raw={}
        )

    estimator.estimate = AsyncMock(side_effect=estimate)

    node = NutritionValidator(estimator=estimator)
    # Floor = 0.15 * 100 = 15g — pasta (10g) fails, chicken (40g) passes.
    state: OrchestratorState = {
        "goals": GoalsDoc(user_id="u1", protein_g=100, calories_max=2000),
        "remaining_macros": MacroSummary(protein_g=50, calories=900),
        "candidate_meals": [
            _candidate("Chicken Salad", "500g chicken breast salad"),
            _candidate("Pasta", "200g pasta in cream sauce"),
        ],
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "daily_sync",
    }
    out = await node(state)
    assert len(out["validated_meals"]) == 1
    assert out["validated_meals"][0].item.name == "Chicken Salad"
    assert out["validated_meals"][0].estimated_protein_g == 40
    assert out["validated_meals"][0].estimated_calories == 550


@pytest.mark.asyncio
async def test_validator_marks_unverified_on_estimator_failure() -> None:
    estimator = MagicMock()
    estimator.estimate = AsyncMock(side_effect=RuntimeError("LLM down"))
    node = NutritionValidator(estimator=estimator)
    state: OrchestratorState = {
        "goals": GoalsDoc(user_id="u1", protein_g=100, calories_max=2000),
        "remaining_macros": MacroSummary(protein_g=50, calories=900),
        "candidate_meals": [_candidate("Wrap", "high-protein wrap")],
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "daily_sync",
    }
    out = await node(state)
    assert len(out["validated_meals"]) == 1
    assert out["validated_meals"][0].nutrition_unverified is True
