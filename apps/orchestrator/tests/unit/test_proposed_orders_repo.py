from datetime import datetime, timedelta

import pytest
from bson import ObjectId
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.proposed_orders_repo import ProposedOrdersRepo


@pytest.mark.asyncio
async def test_create_and_decide():
    db = AsyncMongoMockClient()["test"]
    repo = ProposedOrdersRepo(db)
    pid = await repo.create(
        user_id="u1",
        run_id="r1",
        type_="food",
        items=[{"item_id": "i1", "qty": 1, "price_inr": 349}],
        total_inr=349,
        nutrition_summary={"protein_g": 35, "calories": 580},
    )
    decided = await repo.decide(pid, status="approved")
    assert decided is not None
    assert decided["status"] == "approved"
    assert decided["decided_at"] is not None


@pytest.mark.asyncio
async def test_decide_expired_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = ProposedOrdersRepo(db)
    pid = await repo.create(
        user_id="u1",
        run_id="r1",
        type_="food",
        items=[],
        total_inr=0,
        nutrition_summary=None,
    )
    # backdate to 25h ago
    await db.proposed_orders.update_one(
        {"_id": ObjectId(pid)},
        {"$set": {"created_at": datetime.utcnow() - timedelta(hours=25)}},
    )
    result = await repo.decide(pid, status="approved")
    assert result is None


@pytest.mark.asyncio
async def test_decide_already_decided_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = ProposedOrdersRepo(db)
    pid = await repo.create(
        user_id="u1",
        run_id="r1",
        type_="food",
        items=[],
        total_inr=0,
        nutrition_summary=None,
    )
    first = await repo.decide(pid, status="approved")
    second = await repo.decide(pid, status="approved")
    assert first is not None
    assert second is None  # already decided


@pytest.mark.asyncio
async def test_get_returns_doc_or_none():
    db = AsyncMongoMockClient()["test"]
    repo = ProposedOrdersRepo(db)
    pid = await repo.create(
        user_id="u1",
        run_id="r1",
        type_="instamart",
        items=[],
        total_inr=0,
        nutrition_summary=None,
    )
    doc = await repo.get(pid)
    assert doc is not None
    assert doc["type"] == "instamart"
    assert await repo.get(str(ObjectId())) is None
