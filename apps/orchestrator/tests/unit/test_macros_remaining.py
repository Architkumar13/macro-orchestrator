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


# ── HTTP route smoke-tests ────────────────────────────────────────────────


def test_macros_remaining_endpoint_requires_auth() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    r = client.get("/api/v1/macros/remaining")
    assert r.status_code in (401, 422)


def test_macros_remaining_endpoint_returns_zeros_for_user_without_goals() -> None:
    from fastapi.testclient import TestClient
    from mongomock_motor import AsyncMongoMockClient

    from app.core import deps as deps_mod
    from app.core import security as security_mod
    from app.db.repos.goals_repo import GoalsRepo
    from app.db.repos.intake_repo import IntakeRepo
    from app.main import app

    db = AsyncMongoMockClient()["test"]

    async def fake_user() -> str:
        return "u-without-goals"

    app.dependency_overrides[security_mod.require_user] = fake_user
    app.dependency_overrides[deps_mod.goals_repo] = lambda: GoalsRepo(db)
    app.dependency_overrides[deps_mod.intake_repo] = lambda: IntakeRepo(db)
    try:
        client = TestClient(app)
        r = client.get(
            "/api/v1/macros/remaining", headers={"Authorization": "Bearer fake"}
        )
        assert r.status_code == 200
        body = r.json()
        assert body == {"remaining_calories": 0, "remaining_protein_g": 0}
    finally:
        app.dependency_overrides.clear()
