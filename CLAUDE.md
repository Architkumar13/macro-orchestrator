# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository layout

A pnpm workspace monorepo with three deployable services and one shared package:

- `apps/web` — Next.js 16 / React 19 dashboard (Vercel). Clerk-authed; pure UI, no business logic.
- `apps/orchestrator` — FastAPI + LangGraph 0.2 agent runtime (Render Docker, Singapore). Owns most Mongo collections, runs the two agent graphs, talks to LLMs and MCP.
- `apps/inventory` — Go 1.25 + chi pantry service (Render Docker). REST CRUD + hourly threshold scanner that posts HMAC-signed low-stock webhooks to the orchestrator.
- `packages/mock-fixtures/swiggy` — JSON fixtures backing `MockMCPClient` until real Swiggy MCP access lands. The orchestrator container is built with `rootDir: .` so this directory ships at `/packages/mock-fixtures` inside the image (`MOCK_FIXTURES_DIR` env).

Architecture deep dive: `docs/ARCHITECTURE.md`. Spec/plan: `docs/superpowers/{specs,plans}/`.

## Common commands

```bash
make dev      # docker-compose up mongo + orchestrator + inventory + web (parallel)
make down     # stop docker services
make test     # run all three test suites
make lint     # run all three linters
```

`make dev` runs each app's own Makefile (`apps/*/Makefile`). On macOS, port 8080 is sometimes squatted by Apple's `fpsd`; override with `INV_PORT=8081 make dev`.

### Per-service workflow

```bash
# Orchestrator (Python 3.11, uv)
cd apps/orchestrator
uv run uvicorn app.main:app --reload --port 8000   # dev
uv run pytest -v                                   # all tests
uv run pytest tests/unit/test_recommender.py       # single file
uv run pytest -k test_assessor_handles_empty       # by name
uv run ruff check . && uv run mypy app             # lint (mypy is strict)
uv run ruff format . && uv run ruff check --fix .  # format+autofix

# Inventory (Go 1.25)
cd apps/inventory
go run ./cmd/server                                # dev
go test -race -v ./...                             # all tests (race always on)
go test -race -run TestThresholdScanner ./tests    # single test
go vet ./... && test -z "$(gofmt -l .)"            # lint (CI fails on any gofmt diff)

# Web (Next.js 16)
pnpm --filter web dev                              # dev (or `pnpm dev:web`)
pnpm --filter web lint
pnpm --filter web exec tsc --noEmit                # typecheck (no `pnpm test` defined)
cd apps/web && pnpm exec playwright test           # E2E — requires full stack + Clerk test user
```

CI (`.github/workflows/ci.yml`) runs ruff+mypy+pytest, `go vet`+gofmt+race tests, and `pnpm lint`+`tsc --noEmit` on every push/PR. Render and Vercel deploy independently from green `main`.

## Architecture essentials

### Two LangGraph FSMs, both Mongo-checkpointed

```
DailySync:    assessor → fetcher → validator → recommender → [HITL] → executor
Image2Cart:   extractor → procurement → cart_builder         → [HITL] → executor
```

- Nodes live in `apps/orchestrator/app/graphs/nodes/`, graph wiring in `daily_sync.py`/`image_to_cart.py`, shared state in `state.py`.
- Checkpointing via `langgraph-checkpoint-mongodb` so `interrupt()` HITL pauses survive restarts (hours, even).
- SSE streaming on `GET /api/v1/sync/{run_id}/events` uses `stream_mode=["values","updates"]`. **EventSource can't send headers**, so the route also accepts `?token=<JWT>` and verifies it identically to the `Authorization` header path. Don't add a header-only branch.

### Two protocol-shaped abstractions — these are the swap points

- **`LLMProvider`** (`apps/orchestrator/app/llm/provider.py`) — `extract_ingredients()` + `chat_json()`. Implementations: Anthropic (claude-haiku-4-5, tool-use schema), Gemini (`response_mime_type=application/json`), OpenAI (`response_format=json_schema`). Selected at startup by `LLM_PROVIDER`; per-request override via `X-LLM-Provider` header is wired so the demo can flip live. Same provider also does nutrition estimation; results cache in `nutrition_cache` (SHA-256 keyed, 24h TTL) — there is **no third-party nutrition API**.
- **`MCPCommerceClient`** (`apps/orchestrator/app/mcp/client.py`) — restaurant + Instamart search/menu/cart/order. `MockMCPClient` reads `packages/mock-fixtures/swiggy/`; `SwiggyMCPClient` is the swap target once Builders Club access lands. Flip with `MCP_PROVIDER=swiggy`. **No other code path should depend on which client is active** — the adapter boundary is the only contract.

### Inter-service auth

| Edge | Transport | Auth |
| --- | --- | --- |
| web → orchestrator / inventory | REST (+ SSE for orchestrator) | Clerk JWT (verified server-side via JWKS in both backends) |
| inventory → orchestrator | HTTPS POST | Clerk JWT **plus** HMAC-SHA256 over body+timestamp, idempotency key in `X-Inventory-Event-Id` |
| backends → Mongo | mongo+srv | scoped DB user |

Webhook handler dedupes on `X-Inventory-Event-Id` via a unique index on `restock_events.webhook_event_id`, rejects clock skews >5 min, and stores raw bodies for replay. Don't change this without preserving all three properties.

### Multi-tenancy invariant

Every Mongo collection is keyed on `user_id` (the Clerk subject). Every repo method in `apps/orchestrator/app/db/repos/` is parameterized by `user_id` — there are no global queries. New repo methods must follow the pattern.

### CORS

Both backends lock `allow_origins=[WEB_URL]` (FastAPI `CORSMiddleware`, Go `go-chi/cors`). Adding a second origin means changing both services and `render.yaml`.

### Truststore (orchestrator)

`apps/orchestrator/app/main.py` calls `truststore.inject_into_ssl()` **before any other import** so httpx/Anthropic use the OS trust store (macOS Keychain, etc.) — required behind corporate MITM proxies. Don't reorder those imports.

## Web app: heads-up on Next.js

`apps/web/AGENTS.md` (referenced from `apps/web/CLAUDE.md`) flags that this is **Next.js 16 + React 19 + Tailwind v4** and APIs/conventions may differ from training data. Before writing web code, consult `apps/web/node_modules/next/dist/docs/` (or use Context7 for the live docs) and heed deprecation notices. The web layer has zero business logic — every action calls the orchestrator or inventory with the Clerk JWT.

## Environment

`.env.example` at repo root is the master inventory. Per-service required vars are documented in `docs/DEPLOYMENT.md`. Notable shared keys: `INVENTORY_WEBHOOK_SECRET` (must match between orchestrator and inventory), `CLERK_JWKS_URL` (same in both backends), `WEB_URL` (drives CORS on both backends).

## What's deferred / known gaps

- Real `SwiggyMCPClient` (blocked on Builders Club approval — the manifest at `Swiggy/swiggy-mcp-server-manifest` is the target).
- Daily-nudge cron is implemented but disabled because onboarding doesn't yet capture `email_primary` — see `docs/superpowers/future-tasks.md`.
- GDPR delete endpoint not yet implemented (`docs/PRIVACY.md`).
