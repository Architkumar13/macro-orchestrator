from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient

from app.core import deps as deps_mod
from app.core import security as security_mod
from app.db.repos.carts_repo import CartsRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import MenuItem, OrderResult, Product
from app.main import app
from app.services.sku_resolver import SkuResolution


@pytest.fixture
def _client_and_runs(monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    db = AsyncMongoMockClient()["test"]
    repo = CartsRepo(db)
    runs = RunsRepo(db)
    proposed = ProposedOrdersRepo(db)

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

    async def fake_search_instamart(query: str) -> list[Product]:
        if query == "onion":
            return [Product(
                id="sku_onion_1kg", name="Onion 1kg", category="vegetables",
                brand=None, unit="1kg", price_inr=40, thumbnail_url=None,
            )]
        return []

    fake_mcp.search_instamart = AsyncMock(side_effect=fake_search_instamart)

    async def fake_resolve(*, ingredient_text: str, **_: object) -> SkuResolution | None:
        if ingredient_text == "onion":
            return SkuResolution(sku_id="sku_onion_1kg", qty=1)
        return None

    fake_resolver = AsyncMock()
    fake_resolver.resolve = AsyncMock(side_effect=fake_resolve)

    fake_mcp.place_food_order = AsyncMock(return_value=OrderResult(
        order_id="ord_food_1", status="placed",
        placed_at=__import__("datetime").datetime.utcnow(), raw={},
    ))
    fake_mcp.place_im_order = AsyncMock(return_value=OrderResult(
        order_id="ord_im_1", status="placed",
        placed_at=__import__("datetime").datetime.utcnow(), raw={},
    ))

    app.dependency_overrides[security_mod.require_user] = fake_user
    app.dependency_overrides[deps_mod.carts_repo] = lambda: repo
    app.dependency_overrides[deps_mod.runs_repo] = lambda: runs
    app.dependency_overrides[deps_mod.proposed_repo] = lambda: proposed
    app.dependency_overrides[deps_mod.mcp_client] = lambda: fake_mcp
    app.dependency_overrides[deps_mod.sku_resolver] = lambda: fake_resolver
    yield TestClient(app), runs
    app.dependency_overrides.clear()


@pytest.fixture
def client(_client_and_runs: tuple[TestClient, RunsRepo]) -> TestClient:
    return _client_and_runs[0]


@pytest.fixture
def runs(_client_and_runs: tuple[TestClient, RunsRepo]) -> RunsRepo:
    return _client_and_runs[1]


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


# ── Grocery cart routes (Task 19) ──────────────────────────────────────────


def test_grocery_add_resolves_sku_and_increments(client: TestClient) -> None:
    r = client.post(
        "/api/v1/cart/grocery/add",
        headers=_hdr(),
        json={"ingredient_text": "onion", "qty_value": 2, "qty_unit": "medium"},
    )
    assert r.status_code == 200
    cart = client.get("/api/v1/cart/grocery", headers=_hdr()).json()
    assert any(ln["sku_id"] == "sku_onion_1kg" for ln in cart["lines"])


def test_grocery_add_returns_404_when_no_sku_match(client: TestClient) -> None:
    r = client.post(
        "/api/v1/cart/grocery/add",
        headers=_hdr(),
        json={"ingredient_text": "unobtainium", "qty_value": 1, "qty_unit": "x"},
    )
    assert r.status_code == 404


def test_grocery_add_increments_existing_line_on_repeat(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/grocery/add",
        headers=_hdr(),
        json={"ingredient_text": "onion", "qty_value": 1, "qty_unit": "medium"},
    )
    client.post(
        "/api/v1/cart/grocery/add",
        headers=_hdr(),
        json={"ingredient_text": "onion", "qty_value": 1, "qty_unit": "medium"},
    )
    cart = client.get("/api/v1/cart/grocery", headers=_hdr()).json()
    assert len(cart["lines"]) == 1
    assert cart["lines"][0]["qty"] == 2


# ── Checkout (HITL trigger; non-FSM two-step) ──────────────────────────────


def test_food_checkout_creates_proposed_order_and_clears_cart(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    r = client.post("/api/v1/cart/food/checkout", headers=_hdr())
    assert r.status_code == 200
    assert "proposed_order_id" in r.json()
    cart = client.get("/api/v1/cart/food", headers=_hdr()).json()
    assert cart["lines"] == []


def test_food_checkout_rejects_empty_cart(client: TestClient) -> None:
    r = client.post("/api/v1/cart/food/checkout", headers=_hdr())
    assert r.status_code == 400


def test_grocery_checkout_creates_proposed_order_and_clears_cart(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/cart/grocery/add",
        headers=_hdr(),
        json={"ingredient_text": "onion", "qty_value": 1, "qty_unit": "medium"},
    )
    r = client.post("/api/v1/cart/grocery/checkout", headers=_hdr())
    assert r.status_code == 200
    assert "proposed_order_id" in r.json()
    cart = client.get("/api/v1/cart/grocery", headers=_hdr()).json()
    assert cart["lines"] == []


def test_approve_food_proposed_order_places_via_mcp(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    pid = client.post(
        "/api/v1/cart/food/checkout", headers=_hdr()
    ).json()["proposed_order_id"]
    r = client.post(f"/api/v1/proposed-orders/{pid}/approve", headers=_hdr())
    assert r.status_code == 200
    assert r.json()["status"] == "placed"
    assert r.json()["order_id"] == "ord_food_1"


def test_approve_grocery_proposed_order_places_via_mcp(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/grocery/add",
        headers=_hdr(),
        json={"ingredient_text": "onion", "qty_value": 1, "qty_unit": "medium"},
    )
    pid = client.post(
        "/api/v1/cart/grocery/checkout", headers=_hdr()
    ).json()["proposed_order_id"]
    r = client.post(f"/api/v1/proposed-orders/{pid}/approve", headers=_hdr())
    assert r.status_code == 200
    assert r.json()["order_id"] == "ord_im_1"


def test_approve_is_idempotent(client: TestClient) -> None:
    client.post(
        "/api/v1/cart/food/add",
        headers=_hdr(),
        json={"run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1},
    )
    pid = client.post(
        "/api/v1/cart/food/checkout", headers=_hdr()
    ).json()["proposed_order_id"]
    first = client.post(f"/api/v1/proposed-orders/{pid}/approve", headers=_hdr())
    second = client.post(f"/api/v1/proposed-orders/{pid}/approve", headers=_hdr())
    assert first.json()["order_id"] == second.json()["order_id"]


@pytest.mark.asyncio
async def test_grocery_add_all_missing_skips_in_pantry_and_unresolvable(
    client: TestClient, runs: RunsRepo,
) -> None:
    """Recipe has 3 ingredients: tomato (in_pantry, skipped), onion (resolved),
    unobtainium (no SKU match, skipped). Bulk endpoint adds only onion."""
    await runs.create(run_id="r_recipe", user_id="u1", graph="cook_or_order")
    await runs.set_results(
        run_id="r_recipe",
        results={
            "dish_name": "test",
            "recipes": [{
                "kind": "classic_ghar", "title": "t", "summary": "s",
                "time_min": 30, "instructions": ["x"],
                "ingredients": [
                    {"name": "tomato", "qty_value": 2, "qty_unit": "medium",
                     "in_pantry": True},
                    {"name": "onion", "qty_value": 1, "qty_unit": "medium",
                     "in_pantry": False},
                    {"name": "unobtainium", "qty_value": 1, "qty_unit": "x",
                     "in_pantry": False},
                ],
            }],
            "restaurants": [],
        },
    )
    r = client.post(
        "/api/v1/cart/grocery/add-all-missing",
        headers=_hdr(),
        json={"run_id": "r_recipe", "recipe_kind": "classic_ghar"},
    )
    assert r.status_code == 200
    cart = r.json()
    assert len(cart["lines"]) == 1
    assert cart["lines"][0]["sku_id"] == "sku_onion_1kg"
