from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument


class UsersRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.users

    async def upsert_on_login(
        self, clerk_user_id: str, timezone: str = "UTC"
    ) -> dict[str, Any]:
        doc = await self.col.find_one_and_update(
            {"clerk_user_id": clerk_user_id},
            {
                "$setOnInsert": {
                    "clerk_user_id": clerk_user_id,
                    "timezone": timezone,
                    "created_at": datetime.utcnow(),
                }
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return doc

    async def set_timezone(self, clerk_user_id: str, timezone: str) -> None:
        await self.col.update_one(
            {"clerk_user_id": clerk_user_id}, {"$set": {"timezone": timezone}}
        )

    async def all_users(self) -> list[dict[str, Any]]:
        return [d async for d in self.col.find({})]
