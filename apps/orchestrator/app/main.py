from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.client import close_db, get_db
from app.db.indexes import ensure_indexes
from app.routes import goals as goals_routes
from app.routes import intake as intake_routes
from app.routes import orders as orders_routes
from app.routes import pantry as pantry_routes
from app.routes import proposed_orders as proposed_orders_routes
from app.routes import sync as sync_routes
from app.routes import webhooks as webhook_routes

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(level=settings.log_level)
    await ensure_indexes(get_db())
    log.info("orchestrator.startup", web_url=settings.web_url, mcp=settings.mcp_provider)
    yield
    await close_db()


app = FastAPI(title="Macro-Orchestrator", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().web_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(goals_routes.router)
app.include_router(intake_routes.router)
app.include_router(sync_routes.router)
app.include_router(orders_routes.router)
app.include_router(proposed_orders_routes.router)
app.include_router(pantry_routes.router)
app.include_router(webhook_routes.router)


@app.get("/healthz")
async def healthz() -> dict[str, Any]:
    return {"status": "ok"}


@app.get("/readyz")
async def readyz() -> dict[str, Any]:
    await get_db().command("ping")
    return {"status": "ready"}
