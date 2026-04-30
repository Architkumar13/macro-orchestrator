from datetime import datetime, timedelta
from typing import Any, Literal

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument

HITL_TTL_HOURS = 24


class ProposedOrdersRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.proposed_orders

    async def create(
        self,
        *,
        user_id: str,
        run_id: str,
        type_: Literal["food", "instamart"],
        items: list[dict[str, Any]],
        total_inr: float,
        nutrition_summary: dict[str, Any] | None,
    ) -> str:
        result = await self.col.insert_one(
            {
                "user_id": user_id,
                "run_id": run_id,
                "type": type_,
                "items": items,
                "total_inr": total_inr,
                "nutrition_summary": nutrition_summary,
                "status": "pending_approval",
                "created_at": datetime.utcnow(),
            }
        )
        return str(result.inserted_id)

    async def get(self, proposed_id: str) -> dict[str, Any] | None:
        return await self.col.find_one({"_id": ObjectId(proposed_id)})

    async def decide(
        self,
        proposed_id: str,
        *,
        status: Literal["approved", "rejected"],
    ) -> dict[str, Any] | None:
        cutoff = datetime.utcnow() - timedelta(hours=HITL_TTL_HOURS)
        result = await self.col.find_one_and_update(
            {
                "_id": ObjectId(proposed_id),
                "status": "pending_approval",
                "created_at": {"$gt": cutoff},
            },
            {"$set": {"status": status, "decided_at": datetime.utcnow()}},
            return_document=ReturnDocument.AFTER,
        )
        return result

    async def mark_placed(
        self, proposed_id: str, *, order_id: str | None
    ) -> None:
        await self.col.update_one(
            {"_id": ObjectId(proposed_id)},
            {"$set": {
                "status": "placed",
                "order_id": order_id,
                "placed_at": datetime.utcnow(),
            }},
        )
