import json
import time

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hmac_sign
from app.main import app

_SAMPLE_BODY = {
    "user_id": "u1",
    "pantry_item_id": "p1",
    "name": "Paneer",
    "current_qty": 50,
    "threshold_qty": 100,
    "event_id": "e1",
    "fired_at": "2026-04-29T00:00:00",
}


def test_low_stock_rejects_bad_signature() -> None:
    client = TestClient(app)
    body = json.dumps(_SAMPLE_BODY)
    r = client.post(
        "/api/v1/webhooks/inventory/low-stock",
        content=body,
        headers={
            "X-Inventory-Event-Id": "e1",
            "X-Inventory-Signature": "deadbeef",
            "X-Inventory-Timestamp": str(int(time.time())),
            "Content-Type": "application/json",
        },
    )
    assert r.status_code == 401


def test_low_stock_rejects_stale_timestamp() -> None:
    client = TestClient(app)
    body = json.dumps(_SAMPLE_BODY)
    secret = get_settings().inventory_webhook_secret
    r = client.post(
        "/api/v1/webhooks/inventory/low-stock",
        content=body,
        headers={
            "X-Inventory-Event-Id": "e1",
            "X-Inventory-Signature": hmac_sign(secret, body.encode()),
            "X-Inventory-Timestamp": str(int(time.time()) - 3600),
            "Content-Type": "application/json",
        },
    )
    assert r.status_code == 400
