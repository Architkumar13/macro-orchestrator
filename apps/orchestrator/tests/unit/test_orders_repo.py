import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.orders_repo import OrdersRepo


@pytest.mark.asyncio
async def test_record_and_list():
    db = AsyncMongoMockClient()["test"]
    repo = OrdersRepo(db)
    await repo.record(user_id="u1", run_id="r1", mcp_response={"order_id": "MOCK-1"})
    items = await repo.list_for_user("u1")
    assert len(items) == 1
    assert items[0]["mcp_response"]["order_id"] == "MOCK-1"
