from datetime import datetime
from typing import Any, Literal

from motor.motor_asyncio import AsyncIOMotorDatabase


class RunsRepo:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self.col = db.orchestration_runs

    async def create(
        self,
        *,
        run_id: str,
        user_id: str,
        graph: Literal["daily_sync", "image_to_cart", "cook_or_order"],
    ) -> None:
        await self.col.insert_one(
            {
                "run_id": run_id,
                "user_id": user_id,
                "graph": graph,
                "status": "running",
                "started_at": datetime.utcnow(),
                "state_snapshots": [],
            }
        )

    async def get(self, run_id: str) -> dict[str, Any] | None:
        return await self.col.find_one({"run_id": run_id})

    async def set_status(
        self,
        run_id: str,
        status: Literal[
            "running", "awaiting_hitl", "completed", "failed", "abandoned"
        ],
    ) -> None:
        update: dict[str, Any] = {"$set": {"status": status}}
        if status in ("completed", "failed", "abandoned"):
            update["$set"]["completed_at"] = datetime.utcnow()
        await self.col.update_one({"run_id": run_id}, update)

    async def snapshot(
        self, run_id: str, *, node: str, state: dict[str, Any]
    ) -> None:
        await self.col.update_one(
            {"run_id": run_id},
            {
                "$push": {
                    "state_snapshots": {
                        "ts": datetime.utcnow(),
                        "node": node,
                        "state": state,
                    }
                }
            },
        )

    async def set_results(self, *, run_id: str, results: dict[str, Any]) -> None:
        await self.col.update_one(
            {"run_id": run_id},
            {"$set": {"results": results, "results_set_at": datetime.utcnow()}},
        )
