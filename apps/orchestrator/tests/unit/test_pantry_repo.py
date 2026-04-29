from datetime import datetime

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.pantry_repo import PantryRepo


@pytest.mark.asyncio
async def test_list_for_user_filters_by_user():
    db = AsyncMongoMockClient()["test"]
    await db.pantry_items.insert_many([
        {"_id": "p1", "user_id": "u1", "name": "Paneer", "current_qty": 200,
         "unit": "g", "threshold_qty": 100, "last_updated": datetime.utcnow()},
        {"_id": "p2", "user_id": "u2", "name": "Eggs", "current_qty": 6,
         "unit": "pc", "threshold_qty": 4, "last_updated": datetime.utcnow()},
    ])
    repo = PantryRepo(db)
    items = await repo.list_for_user("u1")
    assert len(items) == 1
    assert items[0].name == "Paneer"
