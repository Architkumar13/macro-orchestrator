from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import IntakeEntry, MacroSummary


class IntakeRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.intake_logs

    async def log(self, entry: IntakeEntry) -> None:
        await self.col.insert_one(entry.model_dump())

    async def summary(self, user_id: str, date: str) -> MacroSummary:
        s = MacroSummary()
        async for doc in self.col.find({"user_id": user_id, "date": date}):
            s.protein_g += doc.get("protein_g", 0)
            s.calories += doc.get("calories", 0)
            s.carbs_g += doc.get("carbs_g", 0)
            s.fat_g += doc.get("fat_g", 0)
        return s

    async def list_today(self, user_id: str, date: str) -> list[IntakeEntry]:
        return [
            IntakeEntry(**{k: v for k, v in doc.items() if k != "_id"})
            async for doc in self.col.find(
                {"user_id": user_id, "date": date}
            ).sort("logged_at", 1)
        ]
