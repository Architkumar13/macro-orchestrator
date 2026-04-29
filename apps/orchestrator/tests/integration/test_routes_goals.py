from fastapi.testclient import TestClient

from app.main import app


def test_put_goals_requires_auth() -> None:
    client = TestClient(app)
    r = client.put(
        "/api/v1/goals", json={"protein_g": 160, "calories_max": 2000}
    )
    assert r.status_code in (401, 422)


def test_get_goals_requires_auth() -> None:
    client = TestClient(app)
    r = client.get("/api/v1/goals")
    assert r.status_code in (401, 422)
