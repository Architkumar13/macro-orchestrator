from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import GoalsDoc, MacroSummary
from app.graphs.nodes.intake_assessor import IntakeAssessor
from app.graphs.state import OrchestratorState


@pytest.mark.asyncio
async def test_assessor_computes_remaining() -> None:
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(
        return_value=GoalsDoc(user_id="u1", protein_g=160, calories_max=2000)
    )
    intake_repo = MagicMock()
    intake_repo.summary = AsyncMock(
        return_value=MacroSummary(protein_g=110, calories=1100)
    )

    node = IntakeAssessor(goals_repo=goals_repo, intake_repo=intake_repo)
    state: OrchestratorState = {
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "daily_sync",
    }
    out = await node(state)
    assert out["remaining_macros"].protein_g == 50
    assert out["remaining_macros"].calories == 900
    assert out["goals"].user_id == "u1"


@pytest.mark.asyncio
async def test_assessor_errors_when_no_goals() -> None:
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(return_value=None)
    intake_repo = MagicMock()
    node = IntakeAssessor(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await node(
        {"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync"}
    )
    assert out["error"] == "goals_not_set"
