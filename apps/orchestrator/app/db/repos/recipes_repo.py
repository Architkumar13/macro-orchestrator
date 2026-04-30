import hashlib
from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import RecipeBundle


def _key(dish_name: str) -> str:
    norm = dish_name.strip().lower()
    return hashlib.sha256(norm.encode()).hexdigest()


class RecipesRepo:
    """Cache of LLM-generated RecipeBundles, keyed by sha256 of the normalized
    dish_name. The 24h TTL on `created_at` is created in app/db/indexes.py.
    """

    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self._coll = db["recipe_cache"]

    async def get(self, dish_name: str) -> RecipeBundle | None:
        doc = await self._coll.find_one({"_id": _key(dish_name)})
        if doc is None:
            return None
        return RecipeBundle(**doc["bundle"])

    async def set(self, dish_name: str, bundle: RecipeBundle) -> None:
        await self._coll.replace_one(
            {"_id": _key(dish_name)},
            {
                "_id": _key(dish_name),
                "dish_name": dish_name.strip(),
                "bundle": bundle.model_dump(),
                "created_at": datetime.utcnow(),
            },
            upsert=True,
        )
