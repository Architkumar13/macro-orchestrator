import asyncio
import json

import pytest

from app.core.sse import SSEBus


@pytest.mark.asyncio
async def test_publish_to_subscriber():
    bus = SSEBus()
    sub = bus.subscribe("run1")
    try:
        await bus.publish("run1", {"type": "node", "node": "Assessor"})
        payload = json.loads(await asyncio.wait_for(sub.get(), 1))
        assert payload["node"] == "Assessor"
    finally:
        bus.unsubscribe("run1", sub)


@pytest.mark.asyncio
async def test_stream_terminates_on_done():
    bus = SSEBus()

    async def producer():
        await asyncio.sleep(0.01)
        await bus.publish("run2", {"type": "node", "node": "A"})
        await bus.publish("run2", {"type": "done"})

    task = asyncio.create_task(producer())
    try:
        events = [e async for e in bus.stream("run2")]
    finally:
        await task
    assert len(events) == 2


@pytest.mark.asyncio
async def test_slow_subscriber_dropped_when_queue_full():
    bus = SSEBus()
    sub = bus.subscribe("run3")
    # Fill the queue past capacity by publishing without draining.
    # Use a small private override of _QUEUE_MAXSIZE for speed; if not exposed,
    # publish 130 events (capacity is 128) and assert the subscriber was
    # unsubscribed.
    for _ in range(130):
        await bus.publish("run3", {"type": "node", "node": "spam"})
    # The slow subscriber should have been evicted.
    assert "run3" not in bus._queues
    # Sanity: the queue we have a handle to is at maxsize but the bus no
    # longer references it.
    assert sub.full()
