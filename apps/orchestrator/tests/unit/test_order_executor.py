from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import OrderResult
from app.graphs.nodes.order_executor import OrderExecutor


@pytest.mark.asyncio
async def test_executor_places_food_order_when_approved():
    proposed = MagicMock()
    proposed.get = AsyncMock(return_value={
        "type": "food", "items": [{"restaurant_id": "r1", "item_id": "i1",
                                    "qty": 1, "price_inr": 349}],
    })
    orders = MagicMock()
    orders.record = AsyncMock(return_value="ord_1")
    runs = MagicMock()
    runs.set_status = AsyncMock()
    mcp = MagicMock()
    mcp.place_food_order = AsyncMock(return_value=OrderResult(
        order_id="MOCK-FOOD-X", status="placed",
        placed_at=datetime.utcnow(), raw={},
    ))

    node = OrderExecutor(mcp=mcp, proposed_repo=proposed, orders_repo=orders, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
        "proposed_order_id": "pid_1", "hitl_status": "approved",
    })
    assert out["final_order_id"] == "ord_1"
    runs.set_status.assert_awaited_with("r1", "completed")


@pytest.mark.asyncio
async def test_executor_marks_failed_on_rejected():
    proposed = MagicMock()
    proposed.get = AsyncMock()
    orders = MagicMock()
    runs = MagicMock()
    runs.set_status = AsyncMock()
    mcp = MagicMock()
    node = OrderExecutor(mcp=mcp, proposed_repo=proposed, orders_repo=orders, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
        "proposed_order_id": "pid_1", "hitl_status": "rejected",
    })
    runs.set_status.assert_awaited_with("r1", "abandoned")
    assert out.get("final_order_id") is None
