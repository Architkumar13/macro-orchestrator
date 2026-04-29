import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.goals_repo import GoalsRepo
from app.domain.types import GoalsDoc


@pytest.mark.asyncio
async def test_upsert_then_get():
    db = AsyncMongoMockClient()["test"]
    repo = GoalsRepo(db)
    await repo.upsert(GoalsDoc(user_id="u1", protein_g=160, calories_max=2000))
    fetched = await repo.get("u1")
    assert fetched is not None
    assert fetched.protein_g == 160


@pytest.mark.asyncio
async def test_get_missing_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = GoalsRepo(db)
    assert await repo.get("nope") is None
