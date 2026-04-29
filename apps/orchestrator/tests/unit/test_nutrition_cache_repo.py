import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.nutrition_cache_repo import NutritionCacheRepo


@pytest.mark.asyncio
async def test_set_then_get_hit():
    db = AsyncMongoMockClient()["test"]
    repo = NutritionCacheRepo(db)
    await repo.set("hash1", {"calories": 200})
    cached = await repo.get("hash1")
    assert cached == {"calories": 200}


@pytest.mark.asyncio
async def test_get_miss_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = NutritionCacheRepo(db)
    assert await repo.get("missing") is None
