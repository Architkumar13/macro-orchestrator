from datetime import datetime

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.restock_events_repo import RestockEventsRepo


@pytest.mark.asyncio
async def test_record_event_is_idempotent_on_event_id():
    db = AsyncMongoMockClient()["test"]
    await db.restock_events.create_index("webhook_event_id", unique=True)
    repo = RestockEventsRepo(db)
    first = await repo.record(
        user_id="u1", pantry_item_id="p1", event_id="e1", fired_at=datetime.utcnow()
    )
    second = await repo.record(
        user_id="u1", pantry_item_id="p1", event_id="e1", fired_at=datetime.utcnow()
    )
    assert first is True
    assert second is False  # duplicate dropped


@pytest.mark.asyncio
async def test_list_pending_returns_only_pending():
    db = AsyncMongoMockClient()["test"]
    await db.restock_events.create_index("webhook_event_id", unique=True)
    repo = RestockEventsRepo(db)
    await repo.record(
        user_id="u1",
        pantry_item_id="p1",
        event_id="e1",
        fired_at=datetime.utcnow(),
    )
    await db.restock_events.update_one(
        {"webhook_event_id": "e1"},
        {"$set": {"status": "ordered"}},
    )
    await repo.record(
        user_id="u1",
        pantry_item_id="p2",
        event_id="e2",
        fired_at=datetime.utcnow(),
    )
    pending = await repo.list_pending("u1")
    assert len(pending) == 1
    assert pending[0]["pantry_item_id"] == "p2"
