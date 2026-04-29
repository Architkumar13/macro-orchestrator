from typing import Any

from fastapi import APIRouter, Depends

from app.core.deps import pantry_repo
from app.core.security import require_user
from app.db.repos.pantry_repo import PantryRepo

router = APIRouter(prefix="/api/v1/pantry-view", tags=["pantry"])


@router.get("")
async def list_pantry(
    user_id: str = Depends(require_user),
    repo: PantryRepo = Depends(pantry_repo),
) -> dict[str, Any]:
    items = await repo.list_for_user(user_id)
    return {"items": [i.model_dump() for i in items]}
