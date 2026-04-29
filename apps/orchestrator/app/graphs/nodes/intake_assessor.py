from datetime import datetime

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.domain.types import MacroSummary
from app.graphs.state import OrchestratorState


class IntakeAssessor:
    def __init__(self, *, goals_repo: GoalsRepo, intake_repo: IntakeRepo) -> None:
        self._goals = goals_repo
        self._intake = intake_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        user_id = state["user_id"]
        goals = await self._goals.get(user_id)
        if goals is None:
            return {**state, "error": "goals_not_set"}
        today = datetime.utcnow().strftime("%Y-%m-%d")
        consumed = await self._intake.summary(user_id, today)
        remaining = MacroSummary(
            protein_g=max(0.0, goals.protein_g - consumed.protein_g),
            calories=max(0.0, goals.calories_max - consumed.calories),
            carbs_g=max(0.0, (goals.carbs_g or 0.0) - consumed.carbs_g),
            fat_g=max(0.0, (goals.fat_g or 0.0) - consumed.fat_g),
        )
        return {
            **state,
            "goals": goals,
            "consumed_today": consumed,
            "remaining_macros": remaining,
        }
