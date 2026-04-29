from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


class OrdersRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.orders

    async def record(
        self,
        *,
        user_id: str,
        run_id: str,
        mcp_response: dict[str, Any],
        status: str = "placed",
    ) -> str:
        result = await self.col.insert_one({
            "user_id": user_id,
            "run_id": run_id,
            "mcp_response": mcp_response,
            "status": status,
            "executed_at": datetime.utcnow(),
        })
        return str(result.inserted_id)

    async def list_for_user(
        self, user_id: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        return [
            d async for d in self.col.find({"user_id": user_id})
                .sort("executed_at", -1)
                .limit(limit)
        ]
