import pytest

from app.core.config import get_settings
from app.db.client import close_db, get_db, reset_caches_for_tests


@pytest.mark.asyncio
async def test_get_db_returns_named_database(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGODB_DB", "test_db")
    # Clear caches so the new env vars are picked up.
    get_settings.cache_clear()
    reset_caches_for_tests()

    db = get_db()
    assert db.name == "test_db"
    await close_db()

    # Restore default cache state for subsequent tests
    get_settings.cache_clear()
    reset_caches_for_tests()
