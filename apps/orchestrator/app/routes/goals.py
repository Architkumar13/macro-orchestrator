from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.deps import goals_repo
from app.core.security import require_user
from app.db.repos.goals_repo import GoalsRepo
from app.domain.types import GoalsDoc

router = APIRouter(prefix="/api/v1/goals", tags=["goals"])


class GoalsIn(BaseModel):
    protein_g: float = Field(gt=0, le=500)
    calories_max: float = Field(gt=0, le=10000)
    carbs_g: float | None = Field(None, ge=0)
    fat_g: float | None = Field(None, ge=0)
    weekly_budget_inr: float | None = Field(None, ge=0)


@router.get("")
async def get_goals(
    user_id: str = Depends(require_user),
    repo: GoalsRepo = Depends(goals_repo),
) -> dict[str, Any]:
    g = await repo.get(user_id)
    if g is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "goals not set")
    return g.model_dump()


@router.put("")
async def put_goals(
    body: GoalsIn,
    user_id: str = Depends(require_user),
    repo: GoalsRepo = Depends(goals_repo),
) -> dict[str, Any]:
    doc = GoalsDoc(user_id=user_id, **body.model_dump())
    await repo.upsert(doc)
    return doc.model_dump()
