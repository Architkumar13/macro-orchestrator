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
    runs.set_status.assert_awaited_once_with("r1", "completed")


@pytest.mark.asyncio
async def test_executor_marks_abandoned_on_rejected():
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
    assert "final_order_id" not in out


@pytest.mark.asyncio
async def test_executor_marks_failed_on_missing_proposed() -> None:
    proposed = MagicMock()
    proposed.get = AsyncMock(return_value=None)
    orders = MagicMock()
    orders.record = AsyncMock()
    runs = MagicMock()
    runs.set_status = AsyncMock()
    mcp = MagicMock()
    node = OrderExecutor(mcp=mcp, proposed_repo=proposed, orders_repo=orders, runs_repo=runs)
    out = await node({
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "daily_sync",
        "proposed_order_id": "pid_missing",
        "hitl_status": "approved",
    })
    runs.set_status.assert_awaited_once_with("r1", "failed")
    assert out["error"] == "proposed_missing"
    orders.record.assert_not_awaited()


@pytest.mark.asyncio
async def test_executor_places_instamart_order_when_approved() -> None:
    proposed = MagicMock()
    proposed.get = AsyncMock(return_value={
        "type": "instamart",
        "items": [
            {"sku_id": "s1", "name": "Paneer 200g", "qty": 1, "price_inr": 90,
             "thumbnail_url": None},
            {"sku_id": "s2", "name": "Onion 1kg", "qty": 2, "price_inr": 40,
             "thumbnail_url": None},
        ],
    })
    orders = MagicMock()
    orders.record = AsyncMock(return_value="ord_im_1")
    runs = MagicMock()
    runs.set_status = AsyncMock()
    mcp = MagicMock()
    mcp.place_im_order = AsyncMock(return_value=OrderResult(
        order_id="MOCK-IM-X", status="placed",
        placed_at=datetime.utcnow(), raw={},
    ))
    node = OrderExecutor(mcp=mcp, proposed_repo=proposed, orders_repo=orders, runs_repo=runs)
    out = await node({
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "image_to_cart",
        "proposed_order_id": "pid_2",
        "hitl_status": "approved",
    })
    assert out["final_order_id"] == "ord_im_1"
    runs.set_status.assert_awaited_once_with("r1", "completed")
    cart_arg = mcp.place_im_order.await_args.args[0]
    assert len(cart_arg) == 2
    assert cart_arg[0].sku_id == "s1"
    assert cart_arg[1].qty == 2
