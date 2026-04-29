import asyncio
from typing import Any, cast

from fastapi import APIRouter, Depends, HTTPException, status
from langchain_core.runnables import RunnableConfig

from app.core.deps import (
    goals_repo,
    intake_repo,
    llm_provider,
    mcp_client,
    nutrition_estimator,
    orders_repo,
    proposed_repo,
    runs_repo,
)
from app.core.security import require_user
from app.core.sse import sse_bus
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.checkpointer import get_checkpointer
from app.graphs.daily_sync import build_daily_sync_graph
from app.graphs.image_to_cart import build_image_to_cart_graph

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])

# Strong refs to background runners so the GC doesn't reap them mid-flight.
_BACKGROUND: set[asyncio.Task[None]] = set()


def _spawn(coro: Any) -> None:
    task = asyncio.create_task(coro)
    _BACKGROUND.add(task)
    task.add_done_callback(_BACKGROUND.discard)


@router.get("")
async def list_orders(
    user_id: str = Depends(require_user),
    repo: OrdersRepo = Depends(orders_repo),
) -> dict[str, Any]:
    items = await repo.list_for_user(user_id)
    return {"orders": [{**i, "_id": str(i["_id"])} for i in items]}


@router.post("/{proposed_id}/approve")
async def approve(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
    runs: RunsRepo = Depends(runs_repo),  # noqa: ARG001 — kept for symmetry
) -> dict[str, str]:
    decided = await proposed.decide(proposed_id, status="approved")
    if decided is None:
        raise HTTPException(
            status.HTTP_410_GONE, "proposed order expired or already decided"
        )
    if decided["user_id"] != user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your order")
    _spawn(_resume(decided=decided, hitl="approved"))
    return {"status": "approved", "run_id": decided["run_id"]}


@router.post("/{proposed_id}/reject")
async def reject(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
) -> dict[str, str]:
    decided = await proposed.decide(proposed_id, status="rejected")
    if decided is None:
        raise HTTPException(
            status.HTTP_410_GONE, "proposed order expired or already decided"
        )
    if decided["user_id"] != user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your order")
    _spawn(_resume(decided=decided, hitl="rejected"))
    return {"status": "rejected", "run_id": decided["run_id"]}


async def _resume(*, decided: dict[str, Any], hitl: str) -> None:
    """Resume a graph from its HITL interrupt with the user's decision.

    LangGraph HITL pattern (verified end-to-end in Phase 10 tests):

        await graph.aupdate_state(config, {"hitl_status": hitl})
        async for ev in graph.astream(None, config=config, ...):
            ...

    Passing ``hitl`` as the first arg of ``astream`` would re-enter the
    graph from its entry point, NOT resume from the interrupt.
    """
    run_id = decided["run_id"]
    graph_type = "daily_sync" if decided["type"] == "food" else "image_to_cart"
    if graph_type == "daily_sync":
        graph = build_daily_sync_graph(
            mcp=mcp_client(),
            llm=llm_provider(),
            estimator=nutrition_estimator(),
            goals_repo=goals_repo(),
            intake_repo=intake_repo(),
            proposed_repo=proposed_repo(),
            runs_repo=runs_repo(),
            orders_repo=orders_repo(),
            checkpointer=await get_checkpointer(),
        )
    else:
        graph = build_image_to_cart_graph(
            mcp=mcp_client(),
            llm=llm_provider(),
            proposed_repo=proposed_repo(),
            runs_repo=runs_repo(),
            orders_repo=orders_repo(),
            checkpointer=await get_checkpointer(),
        )
    config: RunnableConfig = {"configurable": {"thread_id": run_id}}
    await graph.aupdate_state(config, {"hitl_status": hitl})
    final: dict[str, Any] | None = None
    try:
        async for mode, payload in graph.astream(
            None, config=config, stream_mode=["values", "updates"]
        ):
            if mode == "updates":
                for node in payload:
                    await sse_bus.publish(
                        run_id, {"type": "node", "node": node, "status": "done"}
                    )
            elif mode == "values":
                final = cast(dict[str, Any], payload)
        if final and final.get("final_order_id"):
            await sse_bus.publish(
                run_id,
                {"type": "done", "final_order_id": final["final_order_id"]},
            )
        else:
            # Rejected path or other non-execution outcome — still close the stream.
            await sse_bus.publish(
                run_id, {"type": "done", "status": "abandoned"}
            )
    except Exception as e:  # noqa: BLE001
        await sse_bus.publish(run_id, {"type": "error", "message": str(e)})
        await sse_bus.publish(run_id, {"type": "done"})
        await runs_repo().set_status(run_id, "failed")
