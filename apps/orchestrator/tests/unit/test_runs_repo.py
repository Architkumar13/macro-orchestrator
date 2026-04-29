import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.runs_repo import RunsRepo


@pytest.mark.asyncio
async def test_create_then_update_status():
    db = AsyncMongoMockClient()["test"]
    repo = RunsRepo(db)
    await repo.create(run_id="r1", user_id="u1", graph="daily_sync")
    await repo.set_status("r1", "awaiting_hitl")
    fetched = await repo.get("r1")
    assert fetched is not None
    assert fetched["status"] == "awaiting_hitl"


@pytest.mark.asyncio
async def test_completed_status_sets_completed_at():
    db = AsyncMongoMockClient()["test"]
    repo = RunsRepo(db)
    await repo.create(run_id="r1", user_id="u1", graph="daily_sync")
    await repo.set_status("r1", "completed")
    fetched = await repo.get("r1")
    assert fetched is not None
    assert "completed_at" in fetched


@pytest.mark.asyncio
async def test_snapshot_appends_state():
    db = AsyncMongoMockClient()["test"]
    repo = RunsRepo(db)
    await repo.create(run_id="r1", user_id="u1", graph="daily_sync")
    await repo.snapshot(
        "r1", node="Assessor", state={"remaining_macros": {"protein_g": 45}}
    )
    doc = await repo.get("r1")
    assert doc is not None
    assert len(doc["state_snapshots"]) == 1
    assert doc["state_snapshots"][0]["node"] == "Assessor"
