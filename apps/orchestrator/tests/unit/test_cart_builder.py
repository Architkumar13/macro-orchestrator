from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import ProposedCartItem
from app.graphs.nodes.cart_builder import CartBuilder


@pytest.mark.asyncio
async def test_cart_builder_creates_proposed_order_with_total() -> None:
    proposed = MagicMock()
    proposed.create = AsyncMock(return_value="pid_1")
    runs = MagicMock()
    runs.set_status = AsyncMock()
    node = CartBuilder(proposed_repo=proposed, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "matched_skus": [
            ProposedCartItem(sku_id="s1", name="Paneer", qty=2, price_inr=95),
            ProposedCartItem(sku_id="s2", name="Lettuce", qty=1, price_inr=40),
        ],
    })
    assert out["proposed_order_id"] == "pid_1"
    assert out["hitl_status"] == "awaiting"
    proposed.create.assert_awaited_once()
    args, kwargs = proposed.create.call_args
    assert kwargs["total_inr"] == 230
    assert kwargs["type_"] == "instamart"


@pytest.mark.asyncio
async def test_cart_builder_errors_on_empty_skus() -> None:
    proposed = MagicMock()
    proposed.create = AsyncMock()
    runs = MagicMock()
    node = CartBuilder(proposed_repo=proposed, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "matched_skus": [],
    })
    assert out["error"] == "no_skus_matched"
    proposed.create.assert_not_awaited()
