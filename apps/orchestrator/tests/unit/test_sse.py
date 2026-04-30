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


# ── run-channel tests (restored from 62f479a; T15 implementer accidentally deleted) ──


@pytest.mark.asyncio
async def test_publish_to_subscriber() -> None:
    bus = SSEBus()
    sub = bus.subscribe("run1")
    await bus.publish("run1", {"type": "node", "node": "Assessor"})
    payload = json.loads(await asyncio.wait_for(sub.get(), 1))
    assert payload["node"] == "Assessor"


@pytest.mark.asyncio
async def test_stream_terminates_on_done() -> None:
    bus = SSEBus()

    async def producer() -> None:
        await asyncio.sleep(0.01)
        await bus.publish("run2", {"type": "node", "node": "A"})
        await bus.publish("run2", {"type": "done"})

    asyncio.create_task(producer())
    events = [e async for e in bus.stream("run2")]
    assert len(events) == 2


@pytest.mark.asyncio
async def test_slow_subscriber_dropped_when_queue_full() -> None:
    bus = SSEBus()
    sub = bus.subscribe("run3")
    # Publish past capacity (128) without draining; the slow subscriber gets evicted.
    for _ in range(130):
        await bus.publish("run3", {"type": "node", "node": "spam"})
    assert "run3" not in bus._queues
    assert sub.full()
