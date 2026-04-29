"""SSE endpoint must accept the JWT via query param (browser EventSource
cannot set Authorization headers)."""
from fastapi.testclient import TestClient

from app.main import app


def test_sse_requires_token_when_neither_header_nor_query_present() -> None:
    client = TestClient(app)
    r = client.get("/api/v1/sync/abc/events")
    assert r.status_code == 401
    assert "missing token" in r.text.lower()
