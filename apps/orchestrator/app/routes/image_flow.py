import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.deps import (
    inventory_client,
    llm_provider,
    mcp_client,
    nutrition_estimator,
    recipes_repo,
    runs_repo,
)
from app.core.security import require_user_with_jwt
from app.db.repos.recipes_repo import RecipesRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.checkpointer import get_checkpointer
from app.graphs.cook_or_order import build_cook_or_order_graph
from app.routes.sync import _drive, _spawn

router = APIRouter(prefix="/api/v1", tags=["image-flow"])

# Mirror the limits used by POST /api/v1/sync/image so behaviour stays consistent.
MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}


@router.post("/image-flow")
async def start_image_flow(
    image: UploadFile = File(...),
    user_and_token: tuple[str, str] = Depends(require_user_with_jwt),
    runs: RunsRepo = Depends(runs_repo),
    cache: RecipesRepo = Depends(recipes_repo),
) -> dict[str, str]:
    if image.content_type not in ALLOWED_MIME:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "image must be JPEG/PNG/WebP"
        )
    body = await image.read()
    if len(body) > MAX_IMAGE_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "image >5MB")

    user_id, jwt = user_and_token
    run_id = str(uuid.uuid4())
    await runs.create(run_id=run_id, user_id=user_id, graph="cook_or_order")
    _spawn(
        _run_cook_or_order(
            run_id=run_id,
            user_id=user_id,
            image_bytes=body,
            clerk_jwt=jwt,
            cache=cache,
        )
    )
    return {"run_id": run_id}


async def _run_cook_or_order(
    *,
    run_id: str,
    user_id: str,
    image_bytes: bytes,
    clerk_jwt: str,
    cache: RecipesRepo,
) -> None:
    graph = build_cook_or_order_graph(
        llm=llm_provider(),
        mcp=mcp_client(),
        recipes_repo=cache,
        inventory=inventory_client(),
        nutrition=nutrition_estimator(),
        runs_repo=runs_repo(),
        checkpointer=await get_checkpointer(),
    )
    state: dict[str, Any] = {
        "user_id": user_id,
        "run_id": run_id,
        "graph_type": "cook_or_order",
        "image_bytes": image_bytes,
        "clerk_jwt": clerk_jwt,
    }
    await _drive(graph=graph, run_id=run_id, initial=state)
