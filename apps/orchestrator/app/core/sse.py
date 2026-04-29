import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any


class SSEBus:
    """In-process pub-sub keyed on run_id. Each subscriber gets its own queue."""

    def __init__(self) -> None:
        self._queues: dict[str, list[asyncio.Queue[str]]] = {}

    def subscribe(self, run_id: str) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue()
        self._queues.setdefault(run_id, []).append(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue[str]) -> None:
        if run_id in self._queues and q in self._queues[run_id]:
            self._queues[run_id].remove(q)
            if not self._queues[run_id]:
                del self._queues[run_id]

    async def publish(self, run_id: str, event: dict[str, Any]) -> None:
        payload = json.dumps(event)
        for q in self._queues.get(run_id, []):
            await q.put(payload)

    async def stream(self, run_id: str) -> AsyncIterator[dict[str, str]]:
        q = self.subscribe(run_id)
        try:
            while True:
                payload = await q.get()
                yield {"data": payload}
                if json.loads(payload).get("type") == "done":
                    break
        finally:
            self.unsubscribe(run_id, q)


sse_bus = SSEBus()
