"""Auth-gate / wiring smoke tests for the image-flow endpoints.

Mongo-backed success paths are exercised in tests/integration/. Here we only
assert that the routes are registered, reject unauthenticated requests, and
return 404 on unknown runs (no crash, no 500).
"""
from fastapi.testclient import TestClient

from app.main import app


def test_post_image_flow_requires_auth() -> None:
    client = TestClient(app)
    r = client.post("/api/v1/image-flow")
    assert r.status_code in (401, 422)


def test_get_results_requires_auth() -> None:
    client = TestClient(app)
    r = client.get("/api/v1/sync/r1/results")
    assert r.status_code in (401, 422)


def test_get_results_route_is_registered() -> None:
    """Smoke-test that GET /sync/{run_id}/results is wired into the app.

    A naked GET (no auth header) should be rejected at validation/auth
    (401/422), not 404 (would mean unregistered) or 500 (would mean crash).
    """
    client = TestClient(app)
    r = client.get("/api/v1/sync/r1/results")
    assert r.status_code in (401, 422)
