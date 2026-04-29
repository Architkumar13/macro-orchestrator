import json
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any

from app.domain.types import (
    MenuItem,
    OrderResult,
    Product,
    ProposedCartItem,
    Restaurant,
)

# Dev: apps/orchestrator/app/mcp/mock.py -> parents[4] = repo root.
# Prod (Docker): override via MOCK_FIXTURES_DIR — the Dockerfile copies fixtures
# to /packages/mock-fixtures/swiggy and render.yaml sets the env var.
_DEFAULT_FIXTURES = (
    Path(__file__).resolve().parents[4] / "packages" / "mock-fixtures" / "swiggy"
)
_FIXTURES = Path(os.environ.get("MOCK_FIXTURES_DIR", str(_DEFAULT_FIXTURES)))


class MockMCPClient:
    name = "mock"

    def __init__(self, fixtures_dir: Path = _FIXTURES) -> None:
        rest_doc = json.loads((fixtures_dir / "restaurants.json").read_text())
        sku_doc = json.loads((fixtures_dir / "instamart_skus.json").read_text())
        self._restaurants: list[dict[str, Any]] = rest_doc["restaurants"]
        self._skus: list[dict[str, Any]] = sku_doc["skus"]

    async def search_restaurants(
        self, *, location: str, query: str
    ) -> list[Restaurant]:
        q = query.lower().strip()
        out: list[Restaurant] = []
        for r in self._restaurants:
            haystack = (
                r["name"]
                + " "
                + " ".join(r["cuisine"])
                + " "
                + " ".join(item.get("description", "") for item in r["items"])
            ).lower()
            if not q or q in haystack:
                out.append(
                    Restaurant(
                        id=r["id"],
                        name=r["name"],
                        cuisine=r["cuisine"],
                        location=r["location"],
                        rating=r["rating"],
                        delivery_eta_min=r["delivery_eta_min"],
                    )
                )
        return out

    async def list_menu(self, restaurant_id: str) -> list[MenuItem]:
        rest = next(
            (r for r in self._restaurants if r["id"] == restaurant_id), None
        )
        if rest is None:
            return []
        return [
            MenuItem(
                id=i["id"],
                restaurant_id=restaurant_id,
                name=i["name"],
                description=i["description"],
                price_inr=i["price_inr"],
                tags=i.get("tags", []),
            )
            for i in rest["items"]
        ]

    async def place_food_order(
        self, *, restaurant_id: str, items: list[dict[str, Any]]
    ) -> OrderResult:
        oid = f"MOCK-FOOD-{secrets.token_hex(4)}"
        return OrderResult(
            order_id=oid,
            status="placed",
            placed_at=datetime.utcnow(),
            raw={"restaurant_id": restaurant_id, "items": items, "mock": True},
        )

    async def search_instamart(self, query: str) -> list[Product]:
        q = query.lower().strip()
        out: list[Product] = []
        for s in self._skus:
            haystack = (
                s["name"] + " " + " ".join(s.get("search_keywords", []))
            ).lower()
            if not q or q in haystack:
                out.append(
                    Product(
                        id=s["id"],
                        name=s["name"],
                        category=s["category"],
                        brand=s.get("brand"),
                        unit=s["unit"],
                        price_inr=s["price_inr"],
                        thumbnail_url=s.get("thumbnail_url"),
                    )
                )
        return out

    async def place_im_order(self, items: list[ProposedCartItem]) -> OrderResult:
        oid = f"MOCK-IM-{secrets.token_hex(4)}"
        return OrderResult(
            order_id=oid,
            status="placed",
            placed_at=datetime.utcnow(),
            raw={"items": [i.model_dump() for i in items], "mock": True},
        )
