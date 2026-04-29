from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


class NutritionCacheRepo:
    """Mongo-backed cache for the LLM-based nutrition estimator.

    The 24h TTL on fetched_at is created in app/db/indexes.py (Task 3.5).
    """

    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.nutrition_cache

    async def get(self, query_hash: str) -> dict[str, Any] | None:
        doc = await self.col.find_one({"query_hash": query_hash})
        if doc is None:
            return None
        response = doc.get("response")
        return response if isinstance(response, dict) else None

    async def set(self, query_hash: str, response: dict[str, Any]) -> None:
        await self.col.update_one(
            {"query_hash": query_hash},
            {
                "$set": {
                    "query_hash": query_hash,
                    "response": response,
                    "fetched_at": datetime.utcnow(),
                }
            },
            upsert=True,
        )
