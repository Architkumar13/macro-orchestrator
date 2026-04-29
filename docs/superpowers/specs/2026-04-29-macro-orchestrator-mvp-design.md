# Macro-Orchestrator MVP — Design Spec

**Date:** 2026-04-29
**Author:** Archit Kumar (with Claude Code, brainstorming skill)
**Status:** Approved by user, ready for implementation plan
**Goal slice (from product spec):** Resume-grade PoC + tech showcase (C+D) that doubles as the application portfolio for **Swiggy Builders Club** MCP access.

---

## 1. Product Summary

Macro-Orchestrator is an agentic commerce assistant that automates the daily cognitive load of hitting strict macronutrient goals. The MVP demonstrates two flows end-to-end:

1. **Daily Sync** — given remaining macros for the day, the agent finds, validates, and proposes a meal order; the user approves via a HITL gate; a (mocked) Swiggy Food order is placed.
2. **Image-to-Cart** — the user uploads a food photo; a vision model extracts raw ingredients; the agent matches them to (mocked) Swiggy Instamart SKUs and proposes a cart for HITL approval.

A separate Go microservice tracks pantry staples and emits low-stock webhooks, surfacing restock suggestions in the same UI.

The MVP is **multi-user-capable**, **deployed publicly**, and built behind a clean **MCP-adapter abstraction** so that real `mcp.swiggy.com/{food,im}` integration is a one-line config flip once Swiggy Builders Club access is granted.

---

## 2. Decisions Locked During Brainstorming

| Decision | Choice |
|---|---|
| MVP intent | C+D — Startup PoC + Tech Showcase |
| Swiggy MCP integration | **Mocked** in MVP, swappable adapter ready for real access |
| LLM provider | **Switchable** between Anthropic, Gemini, OpenAI behind one Protocol |
| Default LLM model | Claude Haiku 4.5 (vision + reasoning); user can override via env or per-request header |
| Frontend | Next.js 14 App Router + TypeScript + Tailwind + shadcn/ui |
| Auth | Clerk (free tier) |
| Backend | FastAPI + LangGraph (Python 3.11) |
| Inventory service | Go 1.22 + chi + mongo-go-driver |
| Database | MongoDB Atlas M0 (free tier) |
| Daily 5pm nudge | Resend email (replaces push notifications) |
| Nutrition estimation | **LLM-based** (no third-party nutrition API) — Edamam was rejected because of free-tier rate limits + ToS prohibition on automated use, plus poor Indian food coverage |
| LangGraph topology | **Approach 1** — two separate graphs, shared state schema |
| Intake log UX | Free-text **and** curated quick-pick list (autocomplete on common Indian meals) |
| Image storage | Not persisted — only SHA-256 + extracted JSON saved |
| Push notifications, mobile app, OAuth-to-Swiggy, predictive consumption modelling, financial guardrails sub-agent | **OUT** of MVP |

---

## 3. System Architecture

```
┌──────────────────────────┐         ┌──────────────────────────┐
│  Next.js (Vercel)        │  HTTPS  │  FastAPI Orchestrator    │
│  - Clerk auth            │ ──────► │  (Render/Fly)            │
│  - Dashboard / HITL UI   │         │  - LangGraph FSMs        │
│  - Image upload          │ ◄────── │  - Two graphs:           │
│  - SSE for HITL pauses   │  events │    DailySync, Image2Cart │
└──────────────────────────┘         │  - LLMProvider adapter   │
            ▲                        │  - MCPCommerceClient     │
            │ Clerk JWT              │  - LLM nutrition est., Resend
            │                        └─────────┬────────────────┘
            │                                  │ HTTPS (HMAC-signed)
┌───────────────────────────┐                  ▼
│ Go Inventory Service      │           ┌─────────────────────┐
│ (Render/Fly)              │           │ MongoDB Atlas       │
│ - REST CRUD pantry        │ ◄───────► │ - users, goals,     │
│ - Hourly threshold cron   │           │   intake, pantry,   │
│ - Webhook → FastAPI       │           │   orders, sessions  │
└───────────────────────────┘           └─────────────────────┘
```

### 3.1 Service responsibilities

- **Next.js (web)**: UI, Clerk session, SSE consumer, image dropzone. No business logic beyond presentation. All API calls authenticated with Clerk JWT.
- **FastAPI (orchestrator)**: All agent logic, LangGraph FSMs, integrations (LLM, Resend), HITL state, order execution via the MCP adapter. Owns `users`, `goals`, `intake_logs`, `orchestration_runs`, `proposed_orders`, `orders`, `restock_events`, `nutrition_cache` collections.
- **Go (inventory)**: Pantry CRUD, atomic consume, hourly threshold scanner, HMAC-signed webhook to FastAPI. Owns `pantry_items`, `consumption_events` collections (writes); other services may read.

### 3.2 Inter-service communication

- **Frontend → FastAPI**: REST `/api/v1/*` + Server-Sent Events on `/api/v1/sync/{run_id}/events` for live HITL streaming. Auth: `Authorization: Bearer <Clerk JWT>`.
- **Frontend → Go**: REST `/api/v1/*` directly for pantry CRUD. Same Clerk JWT.
- **Both backends ↔ Mongo**: scoped DB users; collections all carry `user_id`.
- **Go → FastAPI** (low-stock webhook): HTTP POST with HMAC-SHA256 signature, idempotency key, timestamp validation (reject if >5 min old).
- **FastAPI → MCP** (Swiggy, today mocked): behind `MCPCommerceClient` Protocol. `MockMCPClient` reads `packages/mock-fixtures/swiggy/*.json`. `SwiggyMCPClient` is a stub raising `NotImplementedError("requires Builders Club access")` until granted.

### 3.3 Repository layout (monorepo)

```
food-calorie/
├── apps/
│   ├── web/              # Next.js + Tailwind + Clerk
│   ├── orchestrator/     # FastAPI + LangGraph (Python 3.11)
│   └── inventory/        # Go 1.22 service
├── packages/
│   └── mock-fixtures/    # Shared JSON: Swiggy menus, Instamart SKUs
├── docs/
│   ├── superpowers/      # specs + plans (this directory)
│   ├── ARCHITECTURE.md   # for Swiggy application
│   ├── DEPLOYMENT.md
│   ├── PRIVACY.md
│   ├── SECURITY.md
│   └── COMPLIANCE.md
└── docker-compose.yml    # local dev: mongo + 3 services
```

### 3.4 Deployment

- **Frontend**: Vercel (free hobby tier), auto-deploy from `main`.
- **Orchestrator + Inventory**: **Render** free tier for MVP (cold-start acceptable for demo); Fly.io as upgrade path. Both yield documented egress IPs satisfying Swiggy's static-IP requirement.
- **Mongo**: Atlas M0 free tier (512 MB), single region (Mumbai or Singapore for India proximity).
- **Secrets** (env vars only, never in repo): Clerk publishable + secret keys; Anthropic / Gemini / OpenAI API key (one set, picked by `LLM_PROVIDER`); Resend API key; MongoDB URI; HMAC inter-service secret. `.env.example` checked in.
- **Local dev**: `docker-compose up` (mongo + orchestrator + inventory) and `pnpm dev` (web). Wrapped by a `Makefile` target.

---

## 4. Data Model

### 4.1 MongoDB collections

```
users                  { _id, clerk_user_id (unique), timezone, created_at }
goals                  { _id, user_id (unique), protein_g, calories_max,
                         carbs_g?, fat_g?, weekly_budget_inr, updated_at }
intake_logs            { _id, user_id, date (YYYY-MM-DD), name, qty_text,
                         source: "free_text"|"curated", protein_g, calories,
                         fat_g?, carbs_g?, logged_at }
                         idx: (user_id, date)
pantry_items           { _id, user_id, name, current_qty, unit,
                         threshold_qty, last_updated }
                         idx: (user_id, name) unique
consumption_events     { _id, user_id, pantry_item_id, qty_consumed,
                         occurred_at }
                         idx: (user_id, occurred_at desc)
restock_events         { _id, user_id, pantry_item_id,
                         webhook_event_id (unique), fired_at,
                         status: "pending"|"notified"|"ordered"|"dismissed" }
orchestration_runs     { _id, user_id, run_id (unique),
                         graph: "daily_sync"|"image_to_cart",
                         status: "running"|"awaiting_hitl"|"completed"
                                |"failed"|"abandoned",
                         state_snapshot, started_at, completed_at? }
                         idx: (user_id, status), (user_id, started_at desc)
proposed_orders        { _id, user_id, run_id, type: "food"|"instamart",
                         items: [...], total_inr, nutrition_summary,
                         status: "pending_approval"|"approved"|"rejected",
                         created_at, decided_at? }
orders                 { _id, user_id, run_id, mcp_response, status,
                         executed_at }
                         idx: (user_id, executed_at desc)
nutrition_cache        { _id, query_hash (unique), response, fetched_at }
                         TTL: 24h  -- caches LLM-based macro estimates
```

Collection ownership boundaries:
- **Go** writes: `pantry_items`, `consumption_events`. Reads its own.
- **FastAPI** writes: everything else. Reads `pantry_items` for the dashboard summary.
- **Restock events** are written by FastAPI (in response to Go's webhook), keyed by `webhook_event_id` for once-only processing.

### 4.2 LangGraph shared state schema

```python
class OrchestratorState(TypedDict, total=False):
    # identity (always present)
    run_id: str
    user_id: str
    graph_type: Literal["daily_sync", "image_to_cart"]

    # daily_sync flow
    goals: GoalsDoc
    consumed_today: MacroSummary           # {protein_g, calories, ...}
    remaining_macros: MacroSummary
    candidate_meals: list[MealCandidate]
    validated_meals: list[MealCandidate]   # passed nutrition threshold
    recommended_meal: MealCandidate | None

    # image_to_cart flow
    image_sha256: str
    extracted_ingredients: list[IngredientItem]   # {name, qty_text, confidence}
    matched_skus: list[ProposedCartItem]          # {sku_id, name, qty, price_inr}

    # shared tail
    proposed_order_id: str | None
    hitl_status: Literal["awaiting", "approved", "rejected"] | None
    final_order_id: str | None
    error: str | None
```

`total=False` lets each graph populate only the fields it needs while keeping a single coherent type for the shared HITL/Executor tail nodes.

### 4.3 End-to-end data flow (Daily Sync example)

1. User clicks "Get tonight's recommendation".
2. `POST /api/v1/sync/daily` creates `orchestration_runs` doc (`status=running`).
3. Graph runs; each node mutates state; LangGraph checkpointer snapshots after each node into Mongo.
4. `Recommender` node creates a `proposed_orders` doc (`status=pending_approval`).
5. Graph hits HITL `interrupt()`; `orchestration_runs.status=awaiting_hitl`.
6. SSE pushes the proposed order to UI.
7. User clicks Approve → `POST /api/v1/orders/{proposed_id}/approve`.
8. Graph resumes; `OrderExecutor` calls `MCPCommerceClient.place_food_order`.
9. Mock returns fake order id; `orders` doc created; run status → `completed`.
10. SSE pushes "done"; UI shows confirmation.

Image-to-Cart is identical except step 2 is `POST /sync/image` (multipart) and step 4 builds an Instamart cart.

---

## 5. Python Orchestrator (FastAPI + LangGraph)

### 5.1 Module layout

```
apps/orchestrator/
├── app/
│   ├── main.py                # FastAPI entry, Clerk middleware, routes
│   ├── routes/
│   │   ├── sync.py            # /sync/daily, /sync/image, /sync/{run_id}/events
│   │   ├── orders.py          # /orders/{id}/approve, /reject
│   │   ├── intake.py          # /intake (POST), /intake/today (GET)
│   │   ├── goals.py           # /goals (GET, PUT)
│   │   └── webhooks.py        # /webhooks/inventory/low-stock
│   ├── graphs/
│   │   ├── state.py           # OrchestratorState TypedDict
│   │   ├── daily_sync.py      # build_daily_sync_graph()
│   │   ├── image_to_cart.py   # build_image_to_cart_graph()
│   │   └── nodes/
│   │       ├── intake_assessor.py
│   │       ├── meal_fetcher.py
│   │       ├── nutrition_validator.py
│   │       ├── recommender.py
│   │       ├── ingredient_extractor.py
│   │       ├── procurement_agent.py
│   │       ├── cart_builder.py
│   │       └── order_executor.py
│   ├── llm/
│   │   ├── provider.py        # LLMProvider Protocol
│   │   ├── anthropic.py       # AnthropicProvider
│   │   ├── gemini.py          # GeminiProvider
│   │   ├── openai.py          # OpenAIProvider
│   │   └── factory.py         # get_llm() reads LLM_PROVIDER env
│   ├── mcp/
│   │   ├── client.py          # MCPCommerceClient Protocol
│   │   ├── mock.py            # MockMCPClient
│   │   └── swiggy.py          # SwiggyMCPClient (stub)
│   ├── integrations/
│   │   ├── nutrition.py       # LLM-based macro estimator + cache
│   │   └── resend.py          # daily 5pm email
│   ├── db/
│   │   ├── client.py          # motor MongoClient singleton
│   │   └── repos/             # one repo per collection
│   └── core/
│       ├── config.py          # pydantic Settings
│       ├── security.py        # Clerk JWT verifier, HMAC verifier
│       └── logging.py         # structlog (json)
└── tests/
    ├── unit/
    ├── integration/
    └── fixtures/
```

### 5.2 LLMProvider abstraction

```python
class LLMProvider(Protocol):
    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        """Vision → structured JSON list of raw ingredients."""

    async def chat_json(self, system: str, user: str, schema: dict) -> dict:
        """Text reasoning with enforced JSON schema output."""
```

Implementations:

| Provider | Vision call | JSON enforcement |
|---|---|---|
| `AnthropicProvider` | `claude-haiku-4-5` with image content block | tool-use with single tool, schema = output |
| `GeminiProvider` | `gemini-1.5-pro` with `inline_data` | `response_mime_type=application/json` + `response_schema` |
| `OpenAIProvider` | `gpt-4o` with `image_url` | `response_format={"type":"json_schema", "json_schema":...}` |

Selected at startup via `LLM_PROVIDER=anthropic|gemini|openai`. Default: `anthropic` (Haiku 4.5). Per-request override via `X-LLM-Provider` header (used in the demo to show provider switching).

### 5.3 MCPCommerceClient abstraction

```python
class MCPCommerceClient(Protocol):
    # Food
    async def search_restaurants(self, location: str, query: str) -> list[Restaurant]: ...
    async def get_menu(self, restaurant_id: str) -> Menu: ...
    async def add_to_food_cart(self, restaurant_id: str, item_id: str, qty: int) -> Cart: ...
    async def place_food_order(self, cart_id: str) -> OrderResult: ...

    # Instamart
    async def search_instamart(self, query: str) -> list[Product]: ...
    async def add_to_im_cart(self, sku_id: str, qty: int) -> Cart: ...
    async def place_im_order(self, cart_id: str) -> OrderResult: ...
```

`MockMCPClient` reads from `packages/mock-fixtures/swiggy/`:
- `restaurants.json` — 10 restaurants × 8 items each, Navi Mumbai area, with realistic descriptions.
- `instamart_skus.json` — 60+ products covering common Indian staples (paneer, soya chunks, oats, eggs, chicken, vegetables, oils, spices).

Returns realistic fake order IDs (`MOCK-FOOD-7af23`, `MOCK-IM-ab891`).

`SwiggyMCPClient` is a stub:
```python
class SwiggyMCPClient:
    async def search_restaurants(self, *args, **kwargs):
        raise NotImplementedError("requires Swiggy Builders Club access")
    # ... same for all methods
```

Selected via `MCP_PROVIDER=mock|swiggy`. Default: `mock`.

### 5.4 Daily Sync graph

```
   START
     ↓
[IntakeAssessor]      reads goals + today's intake_logs → remaining_macros
     ↓
[MealFetcher]         MCPCommerceClient.search_restaurants(location, "high protein");
                      collects candidate items
     ↓
[NutritionValidator]  for each: NutritionEstimator.estimate(item.description) via LLM;
                      keep where protein ≥ 0.7 × remaining.protein
                      and calories ≤ remaining.calories
     ↓
[Recommender]         LLMProvider.chat_json: pick best meal + 1-line rationale;
                      creates proposed_orders doc
     ↓
[HITL interrupt]      hitl_status="awaiting"; run.status="awaiting_hitl";
                      graph pauses; SSE pushes proposed_order to UI
     ↓ (resumed by /orders/{id}/approve)
[OrderExecutor]       if approved: MCPCommerceClient.place_food_order
                      if rejected: mark proposed_order rejected
     ↓
   END
```

### 5.5 Image-to-Cart graph

```
   START
     ↓
[IngredientExtractor]  LLMProvider.extract_ingredients(image_bytes)
                       → list[IngredientItem]
     ↓
[ProcurementAgent]     for each: MCPCommerceClient.search_instamart(name);
                       LLM picks best SKU match (handles "olive oil" → brand)
     ↓
[CartBuilder]          assembles cart, computes total_inr;
                       creates proposed_orders doc (type="instamart")
     ↓
[HITL interrupt]       same pattern as Daily Sync
     ↓
[OrderExecutor]        MCPCommerceClient.place_im_order on approve
     ↓
   END
```

### 5.6 HITL durability

LangGraph `interrupt()` + `AsyncMongoDBSaver` checkpointer (from `langgraph-checkpoint-mongodb`) means the graph can pause for hours/days and resume across server restarts. The checkpointer also gives free state snapshots into the `orchestration_runs` collection.

### 5.7 Nutrition estimation (LLM-based)

- `NutritionEstimator.estimate(query)` calls `LLMProvider.chat_json()` with a tight system prompt and a Pydantic-validated JSON schema returning `{protein_g, calories, carbs_g, fat_g}`.
- Used by both the intake log (after a free-text or curated entry) and the `NutritionValidator` graph node.
- Wrapped with a 24h Mongo-backed cache (`nutrition_cache` collection, TTL index) keyed on `sha256(normalized_query)` to avoid duplicate LLM calls for identical descriptions.
- Why no third-party nutrition API: Edamam, Nutritionix and Spoonacular all combine restrictive free tiers, ToS prohibitions on automated/agentic use, and US-centric food databases that handle Indian dishes poorly. The LLM we already pay for handles Indian food extremely well — accuracy is ~±15–25% (vs ~±5–10% for Edamam on US foods), which is acceptable for macro tracking and is already accommodated by the spec's `nutrition_unverified` flag pattern.
- Failure mode: if the LLM call fails the `NutritionValidator` flags the meal `nutrition_unverified=true` and lets it through — no third-party outage risk now.

### 5.8 Resend usage

- Single APScheduler in-process cron in FastAPI: every day at the user's local 5pm:
  1. Run `IntakeAssessor` → if `remaining.protein > 20g`, run a Daily Sync up to `Recommender`.
  2. Email user via Resend with a link to `/sync/{run_id}` for HITL approval.
- Template at `templates/daily_nudge.html` (Jinja2).

---

## 6. Go Inventory Service

### 6.1 Stack

Go 1.22, `chi` router, `mongo-go-driver`, `robfig/cron/v3` for scheduling, `slog` for structured logging, `go-playground/validator` for input validation. Single binary, ~600 LOC target.

### 6.2 Module layout

```
apps/inventory/
├── cmd/server/main.go
├── internal/
│   ├── api/
│   │   ├── pantry_handler.go
│   │   ├── consume_handler.go
│   │   └── middleware.go      # Clerk JWT verifier (JWKS cache)
│   ├── domain/
│   │   ├── pantry.go
│   │   └── repository.go
│   ├── repo/
│   │   └── mongo_repo.go
│   ├── cron/
│   │   └── threshold_scanner.go
│   ├── webhook/
│   │   └── client.go          # HMAC-signed POST
│   └── config/
│       └── env.go
└── tests/
```

### 6.3 Endpoints (all under `/api/v1`, all require Clerk JWT)

```
GET    /pantry                               list user's items
POST   /pantry                               create
PATCH  /pantry/{id}                          update qty / threshold
DELETE /pantry/{id}
POST   /pantry/{id}/consume                  {qty_consumed} — atomic $inc
GET    /pantry/{id}/consumption?since=...    history
GET    /healthz
GET    /readyz                               Mongo ping
```

### 6.4 Threshold scanner (hourly cron)

```go
cron.AddFunc("5 * * * *", func() {
    ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
    defer cancel()
    items, _ := repo.FindBelowThreshold(ctx)
    for _, item := range items {
        eventID := uuid.NewString()
        if !repo.ClaimRestockEvent(ctx, item.ID, eventID, 24*time.Hour) {
            continue   // 24h dedupe window
        }
        webhookClient.PostLowStock(ctx, LowStockEvent{
            UserID: item.UserID, ItemID: item.ID, Name: item.Name,
            CurrentQty: item.CurrentQty, ThresholdQty: item.ThresholdQty,
            EventID: eventID, FiredAt: time.Now(),
        })
    }
})
```

### 6.5 Webhook protocol

```
POST /webhooks/inventory/low-stock                    (FastAPI side)
Headers:
  X-Inventory-Event-Id: <uuid>                        idempotency key
  X-Inventory-Signature: hmac_sha256(secret, body)
  X-Inventory-Timestamp: <unix>                       reject if > 5 min old
Body: LowStockEvent JSON
```

FastAPI verifies HMAC, validates timestamp, upserts into `restock_events` keyed on `webhook_event_id` (unique index → once-only processing).

---

## 7. Frontend (Next.js)

### 7.1 Stack

Next.js 14 App Router, TypeScript, Tailwind CSS, **shadcn/ui**, Clerk, **TanStack Query**, **Zod**, native `EventSource`, `react-dropzone`, `react-hot-toast`.

### 7.2 Routes

```
/                            Marketing landing
/sign-in, /sign-up           Clerk
/onboarding                  Stepper: goals → pantry seed → intake preference
/dashboard                   Hero: "You have 45g protein remaining today"
                             CTAs: [Recommendation] [Upload photo]
                             Sidebar: today's intake + quick-add
/sync/{run_id}               Live HITL view (SSE)
/pantry                      Table + thresholds + consumption history
/goals                       Edit daily targets
/orders                      History (approved + rejected)
```

### 7.3 HITL approval flow (the centerpiece)

1. User clicks **Get tonight's recommendation** → `POST /api/v1/sync/daily` → router pushes `/sync/{run_id}`.
2. Page opens `EventSource('/api/v1/sync/{run_id}/events')`.
3. Stream emits `{node, status}` per node. UI shows live checklist:
   - ✅ Reading your macros for today
   - ✅ Found 7 nearby restaurants
   - ✅ Nutrition-validated 3 candidate meals
   - ⏳ Picking the best fit…
   - 🟡 Awaiting your approval
4. Final card: proposed order + nutrition breakdown + total cost + Approve / Reject.
5. Approve → `POST /api/v1/orders/{proposed_id}/approve` → SSE streams Executor result → ✅ Order placed.

### 7.4 Image-to-Cart flow

1. Drop image into `/dashboard` dropzone.
2. `POST /api/v1/sync/image` (multipart) → router pushes `/sync/{run_id}`.
3. SSE: ✅ Identified 6 ingredients → ✅ Matched 6/6 SKUs → ⏳ Building cart → 🟡 Awaiting approval.
4. Approval card with thumbnails + per-item price + total.

### 7.5 Auth + multi-tenancy

- Clerk `clerkMiddleware` protects `/dashboard` and `/sync/*`.
- Frontend → API calls include the Clerk session JWT.
- FastAPI + Go each verify via Clerk's JWKS (cached 1h) → extract `sub` (Clerk user ID) → all DB queries filter on `user_id`.

### 7.6 Components

- shadcn/ui for Card, Dialog, Button, Table, Input, Badge.
- One bespoke component: `<HITLApprovalCard>` (centerpiece of the demo).
- Toasts via `react-hot-toast`.

---

## 8. Error Handling

| Failure source | Policy |
|---|---|
| LLM provider down / rate-limited | Retry 3× exp (1s, 4s, 16s) via `tenacity`. Final fail: `state.error` set, run `failed`, UI shows "AI provider temporarily unavailable — try again or switch provider." |
| LLM returns malformed JSON | One auto-repair attempt with re-prompt including the validation error and schema. Then fail. |
| LLM nutrition estimate fails | Same retry policy as the LLM provider row above. Final fail: tag meal `nutrition_unverified=true`, UI shows warning badge. Nutrition is helpful, not load-bearing. |
| `nutrition_cache` miss + LLM rate-limited | Cache hit path tried first. Miss + rate-limited: same `nutrition_unverified` warning. |
| Mock MCP returns empty | Retry with relaxed query. Still empty: friendly UI ("no meals matched — adjust your goal or eat earlier"). |
| Mongo write failure | `motor` built-in retries. Surface as 503 → frontend retry banner. |
| Clerk JWT invalid / expired | 401 → `useAuth` triggers re-auth automatically. |
| HMAC mismatch on Go webhook | 401 + slog `level=ERROR`. Event dropped, never silently accepted. |
| HITL approval after >24h | `/orders/{id}/approve` returns 410 Gone; UI prompts re-run. |
| Image upload too large (>5 MB) / unsupported MIME | 413 / 415 with clear message. Frontend pre-validates + backend re-validates. |
| Vision model extracts nothing | `state.error="no_ingredients_extracted"`; HITL card shows original image + "couldn't identify ingredients — try a clearer photo." Run failed. |

### 8.1 Observability

- Structured logging everywhere: `structlog` (Python), `slog` (Go). Every log tagged with `run_id`, `user_id`, `node`.
- Run timeline visible in `/orders` history (read from `orchestration_runs.state_snapshot`).
- `/healthz` (liveness) + `/readyz` (Mongo ping) on both Python and Go.
- No external APM in MVP; Render/Fly built-in log streaming is sufficient.

---

## 9. Testing Strategy

```
        ┌──────────────────┐
        │ Playwright E2E   │  1 daily-sync happy path,
        │ (Next.js)        │  1 image-to-cart happy path
        └──────────────────┘
        ┌──────────────────────────────┐
        │ Integration tests            │  Full graph runs against Mock MCP +
        │ FastAPI + Go                 │  test Mongo (testcontainers)
        └──────────────────────────────┘
        ┌──────────────────────────────────────────┐
        │ Unit tests                               │
        │ - Each LangGraph node (mocked deps)      │
        │ - Each LLMProvider (recorded responses)  │
        │ - Each repo                              │
        │ - Nutrition estimator (mocked LLM)        │
        │ - Go: pantry_handler, threshold_scanner  │
        │ - Webhook HMAC verifier                  │
        └──────────────────────────────────────────┘
```

- **Python**: `pytest` + `pytest-asyncio`; LLM responses (including nutrition estimation) replayed from JSON fixtures — no live LLM calls in CI.
- **Go**: stdlib `testing`; `testcontainers-go` for real Mongo. `go test -race` mandatory.
- **E2E**: Playwright against `docker-compose up` with mocks and a fixed Clerk test user. Two specs.
- **Coverage targets** (aspirational, not blocking): 80% on graph nodes + repos; 70% on Go service.
- **CI**: GitHub Actions matrix — `lint` (`ruff`, `mypy`, `golangci-lint`, `eslint`) → `test-py` → `test-go` → `test-web` → `e2e`.

---

## 10. Swiggy Builders Club Application Alignment

| Requirement | Deliverable in this design |
|---|---|
| Use case description | README opening + product summary at top of this doc. |
| Integration architecture overview | `docs/ARCHITECTURE.md` (polished version of Section 3). |
| Redirect URI(s) | Production `https://<vercel>.vercel.app/api/auth/swiggy/callback` + `http://localhost:3000/api/auth/swiggy/callback`. Configured in `core/config.py` from day 1. |
| Static IP ranges / gateway IPs | Render's documented egress IPs (or Fly machine IPs). Listed in `docs/DEPLOYMENT.md`. |
| Security contact | Field in config + `docs/SECURITY.md` linked from README. |
| Data handling & privacy declaration | `docs/PRIVACY.md`: no image persistence (only SHA-256), per-tenant scoping, Atlas encryption-at-rest, secrets in env vars only, no third-party data sales. |
| Environment / infrastructure details | `docs/DEPLOYMENT.md` — Render/Fly + Atlas + Vercel + region. |
| Acknowledgement of Swiggy MCP terms | Submitted at application time + `docs/COMPLIANCE.md`. |
| **Use case fit** | Image-to-Instamart + macro-aware Food ordering = exactly Swiggy's stated categories. |
| **Security** | HMAC-signed inter-service webhooks, Clerk JWT verification, no secrets in repo, Mongo network rules, HTTPS-only. |
| **Gradual rollout** | `MockMCP/SwiggyMCP` swap is a 1-line config flip. Once approved: dev → 5 users → general. |
| **Ongoing partnership** | Codebase is a polished public artifact — proves intent to keep building. |

---

## 11. Demo Script (Operational Definition of "MVP Done")

A 5-minute resume-ready video walkthrough:

1. **0:00–0:30** — Landing page, sign in via Clerk.
2. **0:30–1:00** — Onboarding: set goals (160g protein, 2000 cal), add 3 pantry staples.
3. **1:00–1:30** — Log breakfast + lunch via curated-list autocomplete.
4. **1:30–2:30** — Daily Sync: dashboard shows "45g protein remaining" → click recommendation → live SSE checklist → HITL card → approve → mock order ID.
5. **2:30–3:30** — Image-to-Cart: drop chicken-salad photo → live ingredient extraction → matched SKUs → cart preview → approve → mock Instamart order.
6. **3:30–4:30** — Pantry: paneer at 50g/100g → trigger consume → demonstrate Go cron firing → low-stock card surfaces in dashboard.
7. **4:30–5:00** — Settings toggle for `LLM_PROVIDER` → re-run image extraction → same result via Gemini → emphasise the abstraction story.

If all seven steps execute on the deployed URL with no manual intervention beyond the user actions described, the MVP is done.

---

## 12. Out of Scope (deferred to Phase 2+)

- Real Swiggy MCP (integration is ready-to-wire; gated on Builders Club approval).
- Push notifications / mobile app.
- OAuth 2.0 PKCE to Swiggy / Zomato.
- Predictive consumption modelling (regression on usage rates).
- Financial guardrails sub-agent.
- Advanced multi-ingredient macro estimation from images.
- LangGraph supervisor pattern (Approach 3).
- Sentry / Datadog APM.
- i18n / accessibility audit beyond shadcn/ui defaults.

---

## 13. Open Items (resolve before implementation plan)

These are operational, not design — the user can answer in passing:

1. **Anthropic / Gemini / OpenAI API keys**: which one(s) does the user have today? At minimum one is required to demo. The LLM also handles macro estimation (no third-party nutrition API).
2. **Resend signup**: free tier. Plan will include this.
3. **Clerk signup**: free tier. Plan will include this.
4. **MongoDB Atlas signup**: free tier M0. Plan will include this.
5. **Render or Fly preference**: design assumes Render; plan will be Render-default with Fly noted as alternative.
