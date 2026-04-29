from functools import lru_cache
from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings


@lru_cache
def _client() -> AsyncIOMotorClient[dict[str, Any]]:
    s = get_settings()
    return AsyncIOMotorClient(s.mongodb_uri, uuidRepresentation="standard")


def get_db() -> AsyncIOMotorDatabase[dict[str, Any]]:
    return _client()[get_settings().mongodb_db]


async def close_db() -> None:
    if _client.cache_info().currsize:
        _client().close()
        _client.cache_clear()


def reset_caches_for_tests() -> None:
    """Clear the lru_cache singletons. Test-only — do not call from app code."""
    _client.cache_clear()
