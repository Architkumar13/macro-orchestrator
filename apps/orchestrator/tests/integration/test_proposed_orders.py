from fastapi.testclient import TestClient

from app.main import app


def test_get_proposed_requires_auth() -> None:
    client = TestClient(app)
    r = client.get("/api/v1/proposed-orders/abc123")
    assert r.status_code in (401, 422)
