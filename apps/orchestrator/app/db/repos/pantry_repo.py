from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import PantryItem


class PantryRepo:
    """Read-only access to pantry_items. The Go inventory service owns writes."""

    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.pantry_items

    async def list_for_user(self, user_id: str) -> list[PantryItem]:
        out: list[PantryItem] = []
        async for doc in self.col.find({"user_id": user_id}):
            out.append(PantryItem(
                id=str(doc["_id"]),
                user_id=doc["user_id"],
                name=doc["name"],
                current_qty=doc["current_qty"],
                unit=doc["unit"],
                threshold_qty=doc["threshold_qty"],
                last_updated=doc["last_updated"],
            ))
        return out
