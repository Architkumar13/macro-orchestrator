from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import GoalsDoc


class GoalsRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.goals

    async def upsert(self, goals: GoalsDoc) -> None:
        doc = goals.model_dump()
        doc["updated_at"] = datetime.utcnow()
        await self.col.update_one(
            {"user_id": goals.user_id}, {"$set": doc}, upsert=True
        )

    async def get(self, user_id: str) -> GoalsDoc | None:
        doc = await self.col.find_one({"user_id": user_id})
        if doc is None:
            return None
        doc.pop("_id", None)
        return GoalsDoc(**doc)
