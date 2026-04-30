from datetime import date

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo


class MacrosRemaining:
    """Computes today's remaining protein and calories budget for a user.

    Backs the GET /api/v1/macros/remaining endpoint that the image flow's
    Assembler uses to score restaurant candidates against the user's headroom.
    """

    def __init__(self, *, goals_repo: GoalsRepo, intake_repo: IntakeRepo) -> None:
        self._goals = goals_repo
        self._intake = intake_repo

    async def compute(self, *, user_id: str) -> dict[str, float]:
        goals = await self._goals.get(user_id)
        if goals is None:
            return {"remaining_calories": 0, "remaining_protein_g": 0}
        today = date.today().isoformat()
        eaten = await self._intake.summary(user_id, today)
        return {
            "remaining_calories": max(0.0, goals.calories_max - eaten.calories),
            "remaining_protein_g": max(0.0, goals.protein_g - eaten.protein_g),
        }
