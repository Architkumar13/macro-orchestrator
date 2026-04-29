# Macro-Orchestrator

An agentic dietitian and personal shopper. Hits your protein target without
manual calorie counting: snap a meal photo, get a queued Instamart cart;
miss your goal, get a HITL-approved restaurant order at 5pm. Built around two
LangGraph FSMs, switchable LLM and MCP backends, and a Go inventory service
that fires low-stock webhooks.

> Demo: _to be added once deployed_  ·  Walkthrough video: _to be recorded_

---

## Architecture at a glance

```
┌──────────────────────────┐         ┌──────────────────────────┐
│  Next.js (Vercel)        │  HTTPS  │  FastAPI Orchestrator    │
│  - Clerk auth            │ ──────► │  (Render, Docker)        │
│  - Dashboard / HITL UI   │         │  - LangGraph FSMs        │
│  - Image upload          │ ◄────── │  - DailySync, Image2Cart │
│  - SSE for HITL pauses   │  events │  - LLMProvider adapter   │
└──────────────────────────┘         │  - MCPCommerceClient     │
            ▲                        │  - Resend (daily nudge)  │
            │ Clerk JWT              └─────────┬────────────────┘
            │                                  │ HTTPS, HMAC-signed
┌───────────────────────────┐                  ▼
│ Go Inventory Service      │           ┌─────────────────────┐
│ (Render, Docker)          │           │ MongoDB Atlas       │
│ - REST CRUD pantry        │ ◄───────► │                     │
│ - Hourly threshold cron   │           └─────────────────────┘
│ - Webhook → FastAPI       │
└───────────────────────────┘
```

Full overview: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Tech stack

| Layer | Stack |
| --- | --- |
| Web | Next.js 16 · React 19 · Tailwind v4 · shadcn/ui · Clerk 7 · TanStack Query 5 |
| Orchestrator | Python 3.11 · FastAPI · LangGraph 0.2 · `langgraph-checkpoint-mongodb` · Pydantic 2 · Resend · APScheduler |
| Inventory | Go 1.25 · `chi` · `mongo-go-driver` · `keyfunc/v3` · `go-playground/validator` |
| Data | MongoDB Atlas (M0, Mumbai) |
| LLM (switchable) | Claude · Gemini · OpenAI |
| Auth | Clerk JWT (verified server-side via JWKS in both backends) |
| CI | GitHub Actions (ruff/mypy/pytest, vet/gofmt/race tests, eslint/tsc) |
| E2E | Playwright |
| Hosts | Vercel (web) · Render Docker (backends) |

## Signature features

- **Daily Sync** — at 5pm local, the agent looks at remaining macros and
  proposes a high-protein dinner. Pauses on a HITL approval card before
  placing the order via MCP.
- **Image-to-Cart** — drop a meal photo on the dashboard. Vision LLM
  extracts ingredients, the procurement node matches each to an Instamart
  SKU, the cart-builder assembles totals, the user approves.
- **Inventory cron + low-stock webhook** — the Go service runs a threshold
  scanner every hour and fires HMAC-signed events to the orchestrator,
  which dedupes by event ID and proposes a restock cart.
- **Switchable LLMs** — `LLM_PROVIDER=anthropic|gemini|openai` plus a
  per-request `X-LLM-Provider` override so the demo can flip providers
  live without restart.
- **Durable HITL** — LangGraph `interrupt()` checkpointed in Mongo means a
  paused run survives restarts. SSE streams node-by-node progress to the
  browser; `EventSource` can't set headers, so the route also accepts
  `?token=<JWT>`.

## The MCP adapter story

The orchestrator's commerce layer sits behind a single Python `Protocol`:

```python
class MCPCommerceClient(Protocol):
    async def search_restaurants(...) -> list[Restaurant]
    async def get_menu(...) -> Menu
    async def add_to_food_cart(...) -> Cart
    async def place_food_order(...) -> OrderResult
    async def search_instamart(...) -> list[Product]
    async def add_to_im_cart(...) -> Cart
    async def place_im_order(...) -> OrderResult
```

Today, `MockMCPClient` reads from `packages/mock-fixtures/swiggy/` — ten
Navi-Mumbai restaurants and 60+ Instamart SKUs. Once Swiggy Builders Club
access lands, `SwiggyMCPClient` slots in against the manifest at
[`Swiggy/swiggy-mcp-server-manifest`](https://github.com/Swiggy/swiggy-mcp-server-manifest)
and `MCP_PROVIDER=swiggy` flips the system over. No other code path changes
— the adapter boundary is the only contract.

## Quick start

```bash
make dev   # starts mongo + orchestrator + inventory + web
```

Requires: Node 20+, pnpm 10+, Python 3.11+, Go 1.25+, Docker.

The web app comes up at <http://localhost:3000>; orchestrator at
<http://localhost:8000>; inventory at <http://localhost:8080>.

## Tests

```bash
# Python — 94/94, ruff + mypy strict
cd apps/orchestrator && uv run pytest -q

# Go — race-detector enabled
cd apps/inventory && go test -race ./...

# Web — typecheck + lint
pnpm --filter web exec tsc --noEmit && pnpm --filter web lint

# E2E (needs Clerk test user + full stack running)
cd apps/web && pnpm exec playwright test
```

GitHub Actions runs the first three on every push and PR.

## Project docs

- Spec: [`docs/superpowers/specs/`](docs/superpowers/specs/)
- Plan: [`docs/superpowers/plans/`](docs/superpowers/plans/)
- Architecture: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- Deployment: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)
- Privacy: [`docs/PRIVACY.md`](docs/PRIVACY.md)
- Security: [`docs/SECURITY.md`](docs/SECURITY.md)
- Compliance: [`docs/COMPLIANCE.md`](docs/COMPLIANCE.md)
