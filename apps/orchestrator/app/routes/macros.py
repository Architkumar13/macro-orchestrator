from fastapi import APIRouter, Depends

from app.core.deps import goals_repo, intake_repo
from app.core.security import require_user
from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.services.macros_remaining import MacrosRemaining

router = APIRouter(prefix="/api/v1/macros", tags=["macros"])


@router.get("/remaining")
async def remaining(
    user_id: str = Depends(require_user),
    goals: GoalsRepo = Depends(goals_repo),
    intake: IntakeRepo = Depends(intake_repo),
) -> dict[str, float]:
    """Today's remaining calorie + protein budget.

    Backs the navbar's macro headroom widget and the image-flow Order page's
    goal-friendly toggle. Returns {remaining_calories: 0, remaining_protein_g: 0}
    when the user hasn't set goals yet.
    """
    svc = MacrosRemaining(goals_repo=goals, intake_repo=intake)
    return await svc.compute(user_id=user_id)
