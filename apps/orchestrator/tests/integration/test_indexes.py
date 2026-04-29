import pytest
from motor.motor_asyncio import AsyncIOMotorClient

from app.db.indexes import ensure_indexes


@pytest.mark.asyncio
async def test_ensure_indexes_idempotent():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client["test_indexes"]
    try:
        await ensure_indexes(db)
        await ensure_indexes(db)  # second call must not raise
        info = await db.users.index_information()
        assert any("clerk_user_id" in k for k in info)
    finally:
        await client.drop_database("test_indexes")
        client.close()
