"""User-channel SSE endpoint.

Subscribers receive cross-run events for their user_id (cart updates, HITL
prompts from cart checkouts). Authentication mirrors `routes/sync.py`'s
sse_events: bearer token via Authorization header OR `?token=<JWT>` query
param (browser EventSource can't set custom headers).

The stream sends a `keepalive` event every 15 seconds so intermediaries don't
close idle connections, and exits cleanly when the client disconnects.
"""
import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Request
from sse_starlette.sse import EventSourceResponse

from app.core.security import require_user_sse
from app.core.sse import sse_bus

router = APIRouter(prefix="/api/v1/users", tags=["users-events"])

_KEEPALIVE_TIMEOUT_S = 15.0


@router.get("/me/events")
async def user_events(
    request: Request,
    user_id: str = Depends(require_user_sse),
) -> EventSourceResponse:
    queue = sse_bus.subscribe_user(user_id)

    async def gen() -> AsyncIterator[dict[str, str]]:
        try:
            while not await request.is_disconnected():
                try:
                    payload = await asyncio.wait_for(
                        queue.get(), timeout=_KEEPALIVE_TIMEOUT_S
                    )
                    # SSEBus stores JSON strings; pass through as the event data.
                    yield {"event": "message", "data": payload}
                    # If the published event was a terminal `done`, exit cleanly.
                    if json.loads(payload).get("type") == "done":
                        break
                except TimeoutError:
                    yield {"event": "keepalive", "data": ""}
        finally:
            sse_bus.unsubscribe_user(user_id, queue)

    return EventSourceResponse(gen())
