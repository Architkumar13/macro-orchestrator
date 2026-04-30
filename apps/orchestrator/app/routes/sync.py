import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status
from sse_starlette.sse import EventSourceResponse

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
from app.core.security import require_user, require_user_sse
from app.core.sse import sse_bus
from app.db.repos.runs_repo import RunsRepo
from app.graphs.checkpointer import get_checkpointer
from app.graphs.daily_sync import build_daily_sync_graph
from app.graphs.image_to_cart import build_image_to_cart_graph

router = APIRouter(prefix="/api/v1/sync", tags=["sync"])

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}

# Strong refs to background runners so the GC doesn't reap them mid-flight.
_BACKGROUND: set[asyncio.Task[None]] = set()


def _spawn(coro: Any) -> None:
    task = asyncio.create_task(coro)
    _BACKGROUND.add(task)
    task.add_done_callback(_BACKGROUND.discard)


@router.post("/daily")
async def start_daily_sync(
    user_id: str = Depends(require_user),
    x_llm_provider: str | None = Header(default=None),
    runs: RunsRepo = Depends(runs_repo),
) -> dict[str, str]:
    run_id = str(uuid.uuid4())
    await runs.create(run_id=run_id, user_id=user_id, graph="daily_sync")
    _spawn(_run_daily_sync(run_id=run_id, user_id=user_id, llm_override=x_llm_provider))
    return {"run_id": run_id}


@router.post("/image")
async def start_image_to_cart(
    image: UploadFile = File(...),
    user_id: str = Depends(require_user),
    x_llm_provider: str | None = Header(default=None),
    runs: RunsRepo = Depends(runs_repo),
) -> dict[str, str]:
    if image.content_type not in ALLOWED_MIME:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "image must be JPEG/PNG/WebP"
        )
    body = await image.read()
    if len(body) > MAX_IMAGE_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "image >5MB")
    run_id = str(uuid.uuid4())
    await runs.create(run_id=run_id, user_id=user_id, graph="image_to_cart")
    _spawn(
        _run_image_to_cart(
            run_id=run_id, user_id=user_id, image_bytes=body, llm_override=x_llm_provider
        )
    )
    return {"run_id": run_id}


@router.get("/{run_id}/results")
async def get_results(
    run_id: str,
    user_id: str = Depends(require_user),
    runs: RunsRepo = Depends(runs_repo),
) -> dict[str, Any]:
    doc = await runs.get(run_id)
    if doc is None or doc.get("user_id") != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not found")
    results = doc.get("results")
    if results is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not ready")
    if not isinstance(results, dict):
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "results malformed")
    return results


@router.get("/{run_id}/events")
async def sse_events(
    run_id: str,
    user_id: str = Depends(require_user_sse),
    runs: RunsRepo = Depends(runs_repo),
) -> EventSourceResponse:
    doc = await runs.get(run_id)
    if doc is None or doc["user_id"] != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not found")
    return EventSourceResponse(sse_bus.stream(run_id))


# === Background runners ===
#
# Multi-mode streaming: ``stream_mode=["values", "updates"]`` yields tuples
# ``(mode, payload)``. We use "updates" for per-node progress events and
# "values" for the full state (HITL detection). Single-mode "values" does
# NOT yield ``__updates__``; that key never existed in LangGraph's API.


async def _run_daily_sync(
    *, run_id: str, user_id: str, llm_override: str | None
) -> None:
    graph = build_daily_sync_graph(
        mcp=mcp_client(),
        llm=llm_provider(override=llm_override),
        estimator=nutrition_estimator(),
        goals_repo=goals_repo(),
        intake_repo=intake_repo(),
        proposed_repo=proposed_repo(),
        runs_repo=runs_repo(),
        orders_repo=orders_repo(),
        checkpointer=await get_checkpointer(),
    )
    state: dict[str, Any] = {
        "user_id": user_id,
        "run_id": run_id,
        "graph_type": "daily_sync",
    }
    await _drive(graph=graph, run_id=run_id, initial=state)


async def _run_image_to_cart(
    *, run_id: str, user_id: str, image_bytes: bytes, llm_override: str | None
) -> None:
    graph = build_image_to_cart_graph(
        mcp=mcp_client(),
        llm=llm_provider(override=llm_override),
        proposed_repo=proposed_repo(),
        runs_repo=runs_repo(),
        orders_repo=orders_repo(),
        checkpointer=await get_checkpointer(),
    )
    state: dict[str, Any] = {
        "user_id": user_id,
        "run_id": run_id,
        "graph_type": "image_to_cart",
        "image_bytes": image_bytes,
    }
    await _drive(graph=graph, run_id=run_id, initial=state)


_GRAPH_ERROR_MESSAGES = {
    "goals_not_set": "Set your protein and calorie targets in onboarding before running a sync.",
    "no_meals_match": "No restaurant meals matched your remaining macros. Try logging more intake or relaxing your target.",
}

_COOKING_STATE_BY_NODE: dict[str, dict[str, Any]] = {
    # cook_or_order graph
    "vision": {"label": "Tasting the picture", "step": 1, "of": 3},
    "recipe_generator": {"label": "Cooking up options", "step": 2, "of": 3},
    "restaurant_finder": {"label": "Cooking up options", "step": 2, "of": 3},
    "assembler": {"label": "Plating up", "step": 3, "of": 3},
    # daily_sync graph
    "assessor": {"label": "Reading your goals", "step": 1, "of": 3},
    "fetcher": {"label": "Cooking up options", "step": 2, "of": 3},
    "validator": {"label": "Cooking up options", "step": 2, "of": 3},
    "recommender": {"label": "Plating up", "step": 3, "of": 3},
}


async def _drive(*, graph: Any, run_id: str, initial: dict[str, Any]) -> None:
    config = {"configurable": {"thread_id": run_id}}
    awaiting_hitl_emitted = False
    error_emitted = False
    try:
        async for mode, payload in graph.astream(
            initial, config=config, stream_mode=["values", "updates"]
        ):
            if mode == "updates":
                for node in payload:
                    cooking = _COOKING_STATE_BY_NODE.get(node)
                    if cooking is not None:
                        await sse_bus.publish(
                            run_id, {"type": "cooking_state", "node": node, **cooking}
                        )
                    # Keep node event for back-compat / debugging during the transition.
                    await sse_bus.publish(
                        run_id, {"type": "node", "node": node, "status": "done"}
                    )
            elif mode == "values":
                if payload.get("hitl_status") == "awaiting" and not awaiting_hitl_emitted:
                    await sse_bus.publish(
                        run_id,
                        {
                            "type": "awaiting_hitl",
                            "proposed_order_id": payload.get("proposed_order_id"),
                        },
                    )
                    awaiting_hitl_emitted = True
                err = payload.get("error")
                if err and not error_emitted:
                    await sse_bus.publish(
                        run_id,
                        {
                            "type": "error",
                            "message": _GRAPH_ERROR_MESSAGES.get(err, err),
                        },
                    )
                    error_emitted = True
                    await runs_repo().set_status(run_id, "failed")
        if not awaiting_hitl_emitted and not error_emitted:
            if initial.get("graph_type") == "cook_or_order":
                await sse_bus.publish(run_id, {"type": "ready"})
            else:
                await sse_bus.publish(run_id, {"type": "done"})
    except Exception as e:  # noqa: BLE001 — surface any graph error to the SSE stream
        await sse_bus.publish(run_id, {"type": "error", "message": str(e)})
        await sse_bus.publish(run_id, {"type": "done"})
        await runs_repo().set_status(run_id, "failed")
