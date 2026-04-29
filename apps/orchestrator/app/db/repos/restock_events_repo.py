from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError


class RestockEventsRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.restock_events

    async def record(
        self,
        *,
        user_id: str,
        pantry_item_id: str,
        event_id: str,
        fired_at: datetime,
    ) -> bool:
        """Returns True if newly recorded, False if duplicate."""
        try:
            await self.col.insert_one(
                {
                    "user_id": user_id,
                    "pantry_item_id": pantry_item_id,
                    "webhook_event_id": event_id,
                    "fired_at": fired_at,
                    "status": "pending",
                }
            )
            return True
        except DuplicateKeyError:
            return False

    async def list_pending(self, user_id: str) -> list[dict[str, Any]]:
        return [
            d
            async for d in self.col.find(
                {"user_id": user_id, "status": "pending"}
            )
        ]
