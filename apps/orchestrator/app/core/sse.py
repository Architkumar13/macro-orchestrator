import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any

_LOG = logging.getLogger(__name__)

# Per-subscriber queue capacity. A slow EventSource client that doesn't drain
# the stream will see its queue fill, after which we drop *that subscriber*
# (not block the producer). 128 events is generous for HITL flows where each
# graph publishes <20 events end-to-end.
_QUEUE_MAXSIZE = 128


class SSEBus:
    """In-process pub-sub keyed on run_id.

    Each call to ``subscribe`` returns a fresh ``asyncio.Queue`` bound to a
    ``run_id``. Producers call ``publish`` to fan out a JSON-encoded event to
    every subscriber's queue. ``stream`` is the high-level async-iterator
    wrapper that handles cleanup.

    NB: this is single-process. Multi-worker deployments would replace it with
    Redis pub-sub. The interface stays the same.
    """

    def __init__(self) -> None:
        self._queues: dict[str, list[asyncio.Queue[str]]] = {}
        self._user_queues: dict[str, list[asyncio.Queue[str]]] = {}

    def subscribe(self, run_id: str) -> asyncio.Queue[str]:
        """Register a new subscriber. Caller MUST call ``unsubscribe`` when
        done (``stream`` does this in its ``finally`` block; direct callers
        are responsible)."""
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=_QUEUE_MAXSIZE)
        self._queues.setdefault(run_id, []).append(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue[str]) -> None:
        if run_id in self._queues and q in self._queues[run_id]:
            self._queues[run_id].remove(q)
            if not self._queues[run_id]:
                del self._queues[run_id]

    async def publish(self, run_id: str, event: dict[str, Any]) -> None:
        """Fan out ``event`` to every subscriber on ``run_id``.

        If no subscriber is listening at publish time, the event is dropped on
        the floor — the route layer is expected to replay any durable state
        from ``orchestration_runs.state_snapshots`` on EventSource connect.

        Slow subscribers (queues at capacity) are evicted rather than allowed
        to block the producer. Their ``stream`` will then exit on the next
        ``get`` because we close their queue. Better to lose one client than
        the whole orchestrator.
        """
        payload = json.dumps(event)
        # Snapshot the queue list to avoid mutation-during-iteration races.
        queues = list(self._queues.get(run_id, ()))
        for q in queues:
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                _LOG.warning(
                    "sse.subscriber_dropped",
                    extra={"run_id": run_id, "reason": "queue_full"},
                )
                self.unsubscribe(run_id, q)

    def subscribe_user(self, user_id: str) -> asyncio.Queue[str]:
        """Subscribe to cross-run events for a user (cart updates, HITL prompts).

        Caller is responsible for unsubscribing when done. Useful for the
        navbar cart badge and HITL toaster, which both need updates regardless
        of which run produced them.
        """
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=_QUEUE_MAXSIZE)
        self._user_queues.setdefault(user_id, []).append(q)
        return q

    def unsubscribe_user(self, user_id: str, q: asyncio.Queue[str]) -> None:
        if user_id in self._user_queues and q in self._user_queues[user_id]:
            self._user_queues[user_id].remove(q)
            if not self._user_queues[user_id]:
                del self._user_queues[user_id]

    async def publish_user(self, user_id: str, event: dict[str, Any]) -> None:
        """Fan out to every subscriber on this user's channel.

        Same slow-consumer policy as `publish`: a queue at capacity is evicted
        rather than allowed to block the producer.
        """
        payload = json.dumps(event)
        for q in list(self._user_queues.get(user_id, ())):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                _LOG.warning(
                    "sse.user_subscriber_dropped",
                    extra={"user_id": user_id, "reason": "queue_full"},
                )
                self.unsubscribe_user(user_id, q)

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
