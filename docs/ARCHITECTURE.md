# Architecture

Macro-Orchestrator is an agentic commerce assistant: an LLM-driven dietitian
that closes the loop from "you're 40g of protein short today" to "your cart
is queued for approval." This document is the integration overview; the full
spec is at
[`docs/superpowers/specs/2026-04-29-macro-orchestrator-mvp-design.md`](superpowers/specs/2026-04-29-macro-orchestrator-mvp-design.md).

## System diagram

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
│ - REST CRUD pantry        │ ◄───────► │ - users, goals,     │
│ - Hourly threshold cron   │           │   intake, pantry,   │
│ - Webhook → FastAPI       │           │   orders, runs, ... │
└───────────────────────────┘           └─────────────────────┘
```

Three services, one Mongo cluster, one Clerk tenant, one Resend account.

## Service responsibilities

- **`apps/web`** (Next.js 16 + Tailwind v4 + Clerk 7). Dashboard, HITL approval
  card, image dropzone, SSE consumer. Zero business logic — every action calls
  the orchestrator or inventory with `Authorization: Bearer <Clerk JWT>`.
- **`apps/orchestrator`** (FastAPI + LangGraph 0.2 + Mongo + Resend). All
  agent reasoning, two graph FSMs, the LLM and MCP abstractions, HITL
  durability, daily-nudge cron. Owns most collections.
- **`apps/inventory`** (Go 1.25 + chi + Mongo). Pantry CRUD with atomic
  consume, an hourly threshold scanner, and an HMAC-signed webhook that
  fires "low stock" events into the orchestrator.

## LangGraph topology

Two graphs, both checkpointed in Mongo via `langgraph-checkpoint-mongodb` so
they survive restarts and the HITL `interrupt()` can pause for hours.

```
DailySync:    assessor → fetcher → validator → recommender → [HITL] → executor
Image2Cart:   extractor → procurement → cart_builder         → [HITL] → executor
```

Streaming uses LangGraph's multi-mode (`stream_mode=["values", "updates"]`)
piped to the browser via SSE on `/api/v1/sync/{run_id}/events`. EventSource
can't set Authorization headers, so the route also accepts `?token=<JWT>`
and verifies it the same way as the header path.

## LLMProvider abstraction

```python
class LLMProvider(Protocol):
    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]
    async def chat_json(self, system: str, user: str, schema: dict) -> dict
```

Three implementations: `AnthropicProvider` (claude-haiku-4-5, tool-use schema
enforcement), `GeminiProvider` (`response_mime_type=application/json`),
`OpenAIProvider` (`response_format=json_schema`). Selected at startup via
`LLM_PROVIDER`. Per-request override with `X-LLM-Provider` is wired so the
demo can switch providers live.

Same provider does nutrition estimation. Results cache to `nutrition_cache`
(SHA-256 keyed, 24h TTL) so the same `"1 katori dal"` doesn't burn a token
twice.

## MCPCommerceClient abstraction

```python
class MCPCommerceClient(Protocol):
    async def search_restaurants(self, location, query) -> list[Restaurant]
    async def get_menu(self, restaurant_id) -> Menu
    async def add_to_food_cart(...) -> Cart
    async def place_food_order(...) -> OrderResult
    async def search_instamart(...) -> list[Product]
    async def add_to_im_cart(...) -> Cart
    async def place_im_order(...) -> OrderResult
```

`MockMCPClient` (today's default) reads `packages/mock-fixtures/swiggy/*.json`
— ten Navi-Mumbai restaurants and 60+ Instamart SKUs. `SwiggyMCPClient` is
the swap point: when Builders Club access lands, flip `MCP_PROVIDER=swiggy`
and the rest of the system is unchanged.

## Auth + multi-tenancy

- Clerk issues short-lived JWTs to the browser; both backends verify the
  same JWKS URL.
- Every Mongo collection is keyed on `user_id` (the Clerk subject). Every
  repository method is parameterized by `user_id` — there is no global query.
- The Go → FastAPI webhook is HMAC-SHA256 signed with timestamp + idempotency
  key (`X-Inventory-Event-Id`). The orchestrator dedupes on that ID via a
  unique index on `restock_events.webhook_event_id`, rejects skews >5 min,
  and stores raw bodies for replay.

## Inter-service contracts

| Edge | Transport | Auth |
| --- | --- | --- |
| web → orchestrator | REST + SSE | Clerk JWT |
| web → inventory | REST | Clerk JWT |
| inventory → orchestrator | HTTPS POST | HMAC-SHA256 + Clerk JWT |
| both backends → Mongo | mongo+srv | scoped DB user |
| orchestrator → MCP | Protocol | adapter-defined |

CORS is locked to a single `WEB_URL` origin on both backends (FastAPI's
`CORSMiddleware`, Go's `go-chi/cors`).

## What's deferred

- Real `SwiggyMCPClient` (blocked on Builders Club approval).
- Daily-nudge cron is implemented but currently disabled because onboarding
  doesn't yet capture `email_primary` — see `docs/superpowers/future-tasks.md`.
- Automated cleanup / GDPR delete endpoint (see `docs/PRIVACY.md`).
