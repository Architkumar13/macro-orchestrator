from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from langgraph.checkpoint.memory import MemorySaver
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import IngredientItem
from app.graphs.image_to_cart import build_image_to_cart_graph
from app.mcp.mock import MockMCPClient


@pytest.mark.asyncio
async def test_image_to_cart_runs_through_hitl() -> None:
    db = AsyncMongoMockClient()["test"]
    proposed = ProposedOrdersRepo(db)
    runs = RunsRepo(db)
    orders = OrdersRepo(db)
    await runs.create(run_id="r1", user_id="u1", graph="image_to_cart")

    llm = MagicMock()
    llm.extract_ingredients = AsyncMock(
        return_value=[
            IngredientItem(name="paneer", qty_text="200g", confidence=0.9),
            IngredientItem(name="onion", qty_text="2 medium", confidence=0.85),
        ]
    )
    llm.chat_json = AsyncMock(return_value={"chosen_index": 0, "qty": 1})

    saver = MemorySaver()
    graph = build_image_to_cart_graph(
        mcp=MockMCPClient(),
        llm=llm,
        proposed_repo=proposed,
        runs_repo=runs,
        orders_repo=orders,
        checkpointer=saver,
    )
    state: dict[str, Any] = {
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "image_to_cart",
        "image_bytes": b"fake-jpeg",
    }
    config: dict[str, Any] = {"configurable": {"thread_id": "r1"}}
    final: dict[str, Any] | None = None
    async for ev in graph.astream(state, config=config, stream_mode="values"):
        final = ev
    assert final is not None
    assert final["hitl_status"] == "awaiting"
    assert len(final["matched_skus"]) > 0
