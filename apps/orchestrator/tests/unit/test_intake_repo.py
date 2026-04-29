import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.intake_repo import IntakeRepo
from app.domain.types import IntakeEntry


@pytest.mark.asyncio
async def test_log_and_summarize_today():
    db = AsyncMongoMockClient()["test"]
    repo = IntakeRepo(db)
    await repo.log(IntakeEntry(
        user_id="u1", date="2026-04-29", name="Eggs", qty_text="2 eggs",
        source="curated", protein_g=12, calories=140,
    ))
    await repo.log(IntakeEntry(
        user_id="u1", date="2026-04-29", name="Oats", qty_text="1 bowl",
        source="curated", protein_g=6, calories=300,
    ))
    summary = await repo.summary("u1", "2026-04-29")
    assert summary.protein_g == 18
    assert summary.calories == 440


@pytest.mark.asyncio
async def test_list_today_returns_entries_sorted_by_logged_at():
    db = AsyncMongoMockClient()["test"]
    repo = IntakeRepo(db)
    await repo.log(IntakeEntry(
        user_id="u1", date="2026-04-29", name="A", qty_text="x", source="free_text",
    ))
    await repo.log(IntakeEntry(
        user_id="u1", date="2026-04-29", name="B", qty_text="y", source="free_text",
    ))
    entries = await repo.list_today("u1", "2026-04-29")
    assert [e.name for e in entries] == ["A", "B"]
