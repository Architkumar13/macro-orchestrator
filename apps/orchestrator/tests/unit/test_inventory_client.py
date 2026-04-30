import httpx
import pytest

from app.integrations.inventory import InventoryClient


@pytest.mark.asyncio
async def test_list_pantry_returns_typed_items() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/pantry"
        assert request.headers.get("Authorization", "").startswith("Bearer ")
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "p1",
                        "user_id": "u1",
                        "name": "onion",
                        "qty": 2,
                        "unit": "kg",
                        "low_stock_threshold": 1.0,
                    },
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        client = InventoryClient(base_url="http://test", http_client=http)
        items = await client.list_pantry(user_id="u1", clerk_jwt="fake.jwt")
        assert len(items) == 1
        assert items[0].name == "onion"
        assert items[0].qty == 2
