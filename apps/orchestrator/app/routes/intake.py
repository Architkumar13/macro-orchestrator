from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.deps import intake_repo, nutrition_estimator
from app.core.security import require_user
from app.db.repos.intake_repo import IntakeRepo
from app.domain.types import IntakeEntry
from app.integrations.nutrition import NutritionEstimator

router = APIRouter(prefix="/api/v1/intake", tags=["intake"])


class IntakeIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    qty_text: str = Field(min_length=1, max_length=100)
    source: Literal["free_text", "curated"]


@router.post("")
async def log_intake(
    body: IntakeIn,
    user_id: str = Depends(require_user),
    repo: IntakeRepo = Depends(intake_repo),
    estimator: NutritionEstimator = Depends(nutrition_estimator),
) -> dict[str, Any]:
    today = datetime.utcnow().strftime("%Y-%m-%d")
    try:
        nut = await estimator.estimate(f"{body.qty_text} {body.name}")
        protein, cal, carbs, fat = nut.protein_g, nut.calories, nut.carbs_g, nut.fat_g
    except Exception:  # noqa: BLE001 — estimator failure should not block logging
        protein = cal = carbs = fat = 0.0
    entry = IntakeEntry(
        user_id=user_id,
        date=today,
        name=body.name,
        qty_text=body.qty_text,
        source=body.source,
        protein_g=protein,
        calories=cal,
        carbs_g=carbs,
        fat_g=fat,
    )
    await repo.log(entry)
    return entry.model_dump()


@router.get("/today")
async def today(
    user_id: str = Depends(require_user),
    repo: IntakeRepo = Depends(intake_repo),
) -> dict[str, Any]:
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    entries = await repo.list_today(user_id, today_str)
    summary = await repo.summary(user_id, today_str)
    return {
        "date": today_str,
        "summary": summary.model_dump(),
        "entries": [e.model_dump() for e in entries],
    }
