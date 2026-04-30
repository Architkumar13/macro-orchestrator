from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient

from app.core import deps as deps_mod
from app.core import security as security_mod
from app.db.repos.carts_repo import CartsRepo
from app.domain.types import MenuItem
from app.main import app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db = AsyncMongoMockClient()["test"]
    repo = CartsRepo(db)

    async def fake_user() -> str:
        return "u1"

    fake_mcp = AsyncMock()
    fake_mcp.list_menu = AsyncMock(return_value=[
        MenuItem(id="i1", restaurant_id="rest_1", name="Biryani",
                 description="basmati", price_inr=300),
        MenuItem(id="expensive", restaurant_id="rest_1", name="Caviar Bowl",
                 description="luxe", price_inr=600),
        MenuItem(id="i9", restaurant_id="rest_2", name="Burger",
                 description="cheesy", price_inr=200),
    ])

    app.dependency_overrides[security_mod.require_user] = fake_user
    app.dependency_overrides[deps_mod.carts_repo] = lambda: repo
    app.dependency_overrides[deps_mod.mcp_client] = lambda: fake_mcp
    yield TestClient(app)
    app.dependency_overrides.clear()


def _hdr() -> dict[str, str]:
    return {"Authorization": "Bearer fake"}


def test_food_add_creates_cart(client: TestClient) -> None:
    r = client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    assert r.status_code == 200
    cart = r.json()
    assert cart["restaurant_id"] == "rest_1"
    assert len(cart["lines"]) == 1
    assert cart["total_inr"] == 300


def test_food_add_rejects_second_restaurant_without_force(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    r = client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_2", "item_id": "i9", "qty": 1},
    )
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "different_restaurant"


def test_food_add_force_clears_old_lines(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    r = client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_2", "item_id": "i9",
              "qty": 1, "force_clear": True},
    )
    assert r.status_code == 200
    assert r.json()["restaurant_id"] == "rest_2"
    cart = client.get("/api/v1/cart/food", headers=_hdr()).json()
    assert cart["restaurant_id"] == "rest_2"
    assert len(cart["lines"]) == 1


def test_food_add_rejects_when_total_exceeds_1000(client: TestClient) -> None:
    # Two ₹600 items = ₹1200, over the ₹1000 cap.
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "expensive", "qty": 1},
    )
    r = client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "expensive", "qty": 1},
    )
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "cart_total_exceeded"


def test_food_remove_returns_cart_unchanged_for_unknown_item(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    r = client.post(
        "/api/v1/cart/food/remove",
        headers=_hdr(),
        json={"item_id": "does_not_exist"},
    )
    assert r.status_code == 200
    assert len(r.json()["lines"]) == 1


def test_food_remove_clears_restaurant_when_last_line_drops(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    r = client.post(
        "/api/v1/cart/food/remove",
        headers=_hdr(),
        json={"item_id": "i1"},
    )
    assert r.status_code == 200
    cart = r.json()
    assert cart["lines"] == []
    assert cart["restaurant_id"] is None
