from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import GoalsDoc, MacroSummary
from app.services.macros_remaining import MacrosRemaining


@pytest.mark.asyncio
async def test_remaining_subtracts_today_intake_from_goal() -> None:
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(return_value=GoalsDoc(
        user_id="u1", protein_g=160, calories_max=2000,
    ))
    intake_repo = MagicMock()
    intake_repo.summary = AsyncMock(return_value=MacroSummary(
        protein_g=40, calories=800,
    ))
    svc = MacrosRemaining(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await svc.compute(user_id="u1")
    assert out["remaining_calories"] == 1200
    assert out["remaining_protein_g"] == 120
    intake_repo.summary.assert_awaited_once_with("u1", date.today().isoformat())


@pytest.mark.asyncio
async def test_remaining_returns_zero_when_no_goals() -> None:
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(return_value=None)
    intake_repo = MagicMock()
    intake_repo.summary = AsyncMock()
    svc = MacrosRemaining(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await svc.compute(user_id="u1")
    assert out == {"remaining_calories": 0, "remaining_protein_g": 0}
    intake_repo.summary.assert_not_awaited()


@pytest.mark.asyncio
async def test_remaining_clamps_to_zero_when_overshooting_goal() -> None:
    """If user has logged more than their goal, return 0 (not negative)."""
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(return_value=GoalsDoc(
        user_id="u1", protein_g=100, calories_max=1500,
    ))
    intake_repo = MagicMock()
    intake_repo.summary = AsyncMock(return_value=MacroSummary(
        protein_g=120, calories=2000,
    ))
    svc = MacrosRemaining(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await svc.compute(user_id="u1")
    assert out["remaining_calories"] == 0
    assert out["remaining_protein_g"] == 0
