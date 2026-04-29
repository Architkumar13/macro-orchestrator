from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import proposed_repo
from app.core.security import require_user
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo

router = APIRouter(prefix="/api/v1/proposed-orders", tags=["proposed-orders"])


@router.get("/{proposed_id}")
async def get_proposed(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
) -> dict[str, Any]:
    doc = await proposed.get(proposed_id)
    if doc is None or doc["user_id"] != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    return {**doc, "_id": str(doc["_id"])}
