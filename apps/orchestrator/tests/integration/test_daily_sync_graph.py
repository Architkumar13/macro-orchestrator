from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from langgraph.checkpoint.memory import MemorySaver
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import GoalsDoc, MenuItem, OrderResult, Restaurant
from app.graphs.daily_sync import build_daily_sync_graph
from app.integrations.nutrition import NutritionResult


@pytest.mark.asyncio
async def test_daily_sync_runs_to_hitl_then_completes() -> None:
    db = AsyncMongoMockClient()["test"]
    goals = GoalsRepo(db)
    intake = IntakeRepo(db)
    proposed = ProposedOrdersRepo(db)
    runs = RunsRepo(db)
    orders = OrdersRepo(db)
    await goals.upsert(GoalsDoc(user_id="u1", protein_g=50, calories_max=2000))
    await runs.create(run_id="r1", user_id="u1", graph="daily_sync")

    estimator = MagicMock()
    estimator.estimate = AsyncMock(return_value=NutritionResult(
        protein_g=40, calories=550, carbs_g=20, fat_g=15, raw={}
    ))
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"chosen_index": 0, "rationale": "ok"})

    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(
            id="rest_001",
            name="Behrouz Biryani",
            cuisine=["Indian"],
            location="Vashi",
            rating=4.3,
            delivery_eta_min=35,
        ),
    ])
    mcp.list_menu = AsyncMock(return_value=[
        MenuItem(
            id="item_001_01",
            restaurant_id="rest_001",
            name="Murgh Biryani",
            description="High-protein chicken biryani with 250g chicken",
            price_inr=349,
            tags=["chicken", "high-protein"],
        ),
    ])
    mcp.place_food_order = AsyncMock(return_value=OrderResult(
        order_id="MOCK-FOOD-X",
        status="placed",
        placed_at=datetime.utcnow(),
        raw={},
    ))

    saver = MemorySaver()
    graph = build_daily_sync_graph(
        mcp=mcp, llm=llm, estimator=estimator,
        goals_repo=goals, intake_repo=intake,
        proposed_repo=proposed, runs_repo=runs, orders_repo=orders,
        checkpointer=saver,
    )
    state: dict[str, Any] = {"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync"}
    config: dict[str, Any] = {"configurable": {"thread_id": "r1"}}

    final_state: dict[str, Any] | None = None
    async for ev in graph.astream(state, config=config, stream_mode="values"):
        final_state = ev
    assert final_state is not None
    assert final_state["hitl_status"] == "awaiting"
    assert final_state["proposed_order_id"] is not None

    await graph.aupdate_state(config, {"hitl_status": "approved"})
    async for ev in graph.astream(None, config=config, stream_mode="values"):
        final_state = ev
    assert final_state is not None
    assert final_state.get("final_order_id") is not None
