import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.users_repo import UsersRepo


@pytest.mark.asyncio
async def test_upsert_idempotent_preserves_first_timezone():
    db = AsyncMongoMockClient()["test"]
    repo = UsersRepo(db)
    a = await repo.upsert_on_login("user_x", timezone="Asia/Kolkata")
    b = await repo.upsert_on_login("user_x", timezone="UTC")
    assert a["clerk_user_id"] == b["clerk_user_id"]
    # timezone preserved from first insert (because $setOnInsert, not $set)
    assert b["timezone"] == "Asia/Kolkata"


@pytest.mark.asyncio
async def test_set_timezone_overrides():
    db = AsyncMongoMockClient()["test"]
    repo = UsersRepo(db)
    await repo.upsert_on_login("user_x", timezone="UTC")
    await repo.set_timezone("user_x", "Asia/Kolkata")
    users = await repo.all_users()
    assert len(users) == 1
    assert users[0]["timezone"] == "Asia/Kolkata"
