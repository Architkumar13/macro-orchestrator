import asyncio
import json

import pytest

from app.core.sse import SSEBus


@pytest.mark.asyncio
async def test_subscribe_user_receives_published_message() -> None:
    bus = SSEBus()
    queue = bus.subscribe_user("u1")
    await bus.publish_user("u1", {"type": "cart_updated", "cart_kind": "food", "count": 1})
    payload = await asyncio.wait_for(queue.get(), timeout=1.0)
    msg = json.loads(payload)
    assert msg["type"] == "cart_updated"
    assert msg["cart_kind"] == "food"


@pytest.mark.asyncio
async def test_publish_user_does_not_leak_to_run_subscribers() -> None:
    bus = SSEBus()
    run_q = bus.subscribe("run-1")
    bus.subscribe_user("u1")
    await bus.publish_user("u1", {"type": "x"})
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(run_q.get(), timeout=0.1)


@pytest.mark.asyncio
async def test_publish_to_run_does_not_leak_to_user_subscribers() -> None:
    bus = SSEBus()
    user_q = bus.subscribe_user("u1")
    bus.subscribe("run-1")
    await bus.publish("run-1", {"type": "node", "node": "vision", "status": "done"})
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(user_q.get(), timeout=0.1)


@pytest.mark.asyncio
async def test_unsubscribe_user_removes_queue() -> None:
    bus = SSEBus()
    q = bus.subscribe_user("u1")
    bus.unsubscribe_user("u1", q)
    # After unsubscribe, publish should not enqueue anything to the orphaned queue.
    await bus.publish_user("u1", {"type": "x"})
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(q.get(), timeout=0.1)
