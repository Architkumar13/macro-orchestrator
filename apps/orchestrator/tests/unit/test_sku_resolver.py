from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import Product
from app.services.sku_resolver import SkuResolver


@pytest.mark.asyncio
async def test_sku_resolver_picks_best_match_via_llm() -> None:
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"sku_id": "sku_onion_1kg", "qty": 1})
    mcp = MagicMock()
    mcp.search_instamart = AsyncMock(return_value=[
        Product(id="sku_onion_1kg", name="Onion 1kg", category="vegetables",
                brand=None, unit="1kg", price_inr=40, thumbnail_url=None),
        Product(id="sku_onion_500g", name="Onion 500g", category="vegetables",
                brand=None, unit="500g", price_inr=22, thumbnail_url=None),
    ])
    resolver = SkuResolver(llm=llm, mcp=mcp)
    out = await resolver.resolve(
        ingredient_text="onion", desired_qty_value=2, qty_unit="medium"
    )
    assert out is not None
    assert out.sku_id == "sku_onion_1kg"
    assert out.qty == 1
    mcp.search_instamart.assert_awaited_once_with("onion")


@pytest.mark.asyncio
async def test_sku_resolver_returns_none_when_no_match() -> None:
    llm = MagicMock()
    llm.chat_json = AsyncMock()
    mcp = MagicMock()
    mcp.search_instamart = AsyncMock(return_value=[])
    resolver = SkuResolver(llm=llm, mcp=mcp)
    result = await resolver.resolve(
        ingredient_text="unobtainium", desired_qty_value=1, qty_unit="x"
    )
    assert result is None
    llm.chat_json.assert_not_awaited()
