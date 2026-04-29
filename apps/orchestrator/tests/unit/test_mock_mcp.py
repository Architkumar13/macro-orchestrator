import pytest

from app.mcp.mock import MockMCPClient


@pytest.mark.asyncio
async def test_search_restaurants_filters_by_query() -> None:
    client = MockMCPClient()
    results = await client.search_restaurants(location="Vashi", query="biryani")
    assert len(results) > 0
    assert any(
        "biryani" in r.name.lower() or "biryani" in " ".join(r.cuisine).lower()
        for r in results
    )


@pytest.mark.asyncio
async def test_list_menu_returns_items_for_restaurant() -> None:
    client = MockMCPClient()
    restaurants = await client.search_restaurants(location="any", query="")
    rid = restaurants[0].id
    menu = await client.list_menu(rid)
    assert len(menu) == 8


@pytest.mark.asyncio
async def test_search_instamart_finds_paneer() -> None:
    client = MockMCPClient()
    products = await client.search_instamart("paneer")
    assert len(products) > 0
    assert all("paneer" in p.name.lower() for p in products)


@pytest.mark.asyncio
async def test_place_food_order_returns_mock_id() -> None:
    client = MockMCPClient()
    result = await client.place_food_order(restaurant_id="rest_001", items=[])
    assert result.order_id.startswith("MOCK-FOOD-")
    assert result.status == "placed"


@pytest.mark.asyncio
async def test_list_menu_returns_empty_for_unknown_restaurant() -> None:
    client = MockMCPClient()
    menu = await client.list_menu("rest_does_not_exist")
    assert menu == []
