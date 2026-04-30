# truststore makes httpx/anthropic use the OS trust store (macOS Keychain,
# Windows cert store, Linux ca-certificates) instead of certifi's bundled
# roots — required behind corporate MITM proxies. Must run before any TLS
# socket is created.
import truststore

truststore.inject_into_ssl()

from collections.abc import AsyncIterator  # noqa: E402
from contextlib import asynccontextmanager  # noqa: E402
from typing import Any  # noqa: E402

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging, get_logger  # noqa: E402
from app.db.client import close_db, get_db  # noqa: E402
from app.db.indexes import ensure_indexes  # noqa: E402
from app.routes import carts as carts_routes  # noqa: E402
from app.routes import goals as goals_routes  # noqa: E402
from app.routes import image_flow as image_flow_routes  # noqa: E402
from app.routes import intake as intake_routes  # noqa: E402
from app.routes import macros as macros_routes  # noqa: E402
from app.routes import orders as orders_routes  # noqa: E402
from app.routes import pantry as pantry_routes  # noqa: E402
from app.routes import proposed_orders as proposed_orders_routes  # noqa: E402
from app.routes import sync as sync_routes  # noqa: E402
from app.routes import users_events as users_events_routes  # noqa: E402
from app.routes import webhooks as webhook_routes  # noqa: E402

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


app.include_router(carts_routes.router)
app.include_router(goals_routes.router)
app.include_router(intake_routes.router)
app.include_router(sync_routes.router)
app.include_router(image_flow_routes.router)
app.include_router(macros_routes.router)
app.include_router(orders_routes.router)
app.include_router(proposed_orders_routes.router)
app.include_router(pantry_routes.router)
app.include_router(users_events_routes.router)
app.include_router(webhook_routes.router)


@app.get("/healthz")
async def healthz() -> dict[str, Any]:
    return {"status": "ok"}


@app.get("/readyz")
async def readyz() -> dict[str, Any]:
    await get_db().command("ping")
    return {"status": "ready"}
