import asyncio
import json

import pytest

from app.core.sse import SSEBus


@pytest.mark.asyncio
async def test_publish_to_subscriber():
    bus = SSEBus()
    sub = bus.subscribe("run1")
    await bus.publish("run1", {"type": "node", "node": "Assessor"})
    payload = json.loads(await asyncio.wait_for(sub.get(), 1))
    assert payload["node"] == "Assessor"


@pytest.mark.asyncio
async def test_stream_terminates_on_done():
    bus = SSEBus()

    async def producer():
        await asyncio.sleep(0.01)
        await bus.publish("run2", {"type": "node", "node": "A"})
        await bus.publish("run2", {"type": "done"})

    asyncio.create_task(producer())
    events = [e async for e in bus.stream("run2")]
    assert len(events) == 2
