import time
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.core.config import get_settings
from app.core.deps import restock_repo
from app.core.security import hmac_verify
from app.core.sse import sse_bus
from app.db.repos.restock_events_repo import RestockEventsRepo
from app.domain.types import LowStockEvent

router = APIRouter(prefix="/api/v1/webhooks/inventory", tags=["webhooks"])

# Reject timestamps more than this many seconds away from the server clock.
# Tight enough to prevent replay; loose enough to tolerate ordinary skew.
CLOCK_SKEW_SEC = 300


@router.post("/low-stock")
async def low_stock(
    request: Request,
    x_inventory_event_id: str = Header(...),
    x_inventory_signature: str = Header(...),
    x_inventory_timestamp: str = Header(...),
    repo: RestockEventsRepo = Depends(restock_repo),
) -> dict[str, Any]:
    body = await request.body()
    secret = get_settings().inventory_webhook_secret
    if not hmac_verify(secret, body, x_inventory_signature):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "bad signature")
    try:
        ts = int(x_inventory_timestamp)
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad timestamp") from e
    if abs(time.time() - ts) > CLOCK_SKEW_SEC:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "stale timestamp")

    event = LowStockEvent.model_validate_json(body)
    new_event = await repo.record(
        user_id=event.user_id,
        pantry_item_id=event.pantry_item_id,
        event_id=x_inventory_event_id,
        fired_at=event.fired_at or datetime.utcnow(),
    )
    if new_event:
        await sse_bus.publish(
            f"user:{event.user_id}",
            {
                "type": "low_stock",
                "name": event.name,
                "current_qty": event.current_qty,
                "threshold_qty": event.threshold_qty,
            },
        )
    return {"accepted": new_event}
