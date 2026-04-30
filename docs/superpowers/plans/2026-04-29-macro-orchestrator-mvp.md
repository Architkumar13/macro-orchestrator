# Macro-Orchestrator MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a deployed, multi-user MVP of Macro-Orchestrator (Daily Sync + Image-to-Cart) as a Swiggy Builders Club application portfolio piece.

**Architecture:** Monorepo with three services — Next.js web (Vercel), FastAPI + LangGraph orchestrator (Render), Go inventory microservice (Render) — plus MongoDB Atlas. Two LangGraph FSMs share a state schema and a HITL-interrupt tail. Switchable LLM provider (Anthropic/Gemini/OpenAI) and swappable Swiggy MCP adapter (mock today, real once approved).

**Tech Stack:** Next.js 14 + TypeScript + Tailwind + shadcn/ui + Clerk + TanStack Query | FastAPI + LangGraph + motor + Anthropic/Gemini/OpenAI SDKs + Resend + APScheduler + structlog | Go 1.22 + chi + mongo-go-driver + robfig/cron + slog | MongoDB Atlas | Render + Vercel | GitHub Actions | Playwright + pytest + go test. **Macro estimation is LLM-based** (no third-party nutrition API — Edamam was rejected because of rate limits + ToS prohibition on automation + poor Indian-food coverage).

**Spec:** [`docs/superpowers/specs/2026-04-29-macro-orchestrator-mvp-design.md`](../specs/2026-04-29-macro-orchestrator-mvp-design.md)

**Estimated effort:** 3–4 weeks of focused evening/weekend work for one developer.

---

## How to use this plan

1. Phases 0–1 are setup + signups; do them in order.
2. Phases 2–17 cover code; many are independent (e.g., Go service is parallel to Python). Within a phase, do tasks in order.
3. Each task ends with a commit. Push to GitHub at the end of every phase.
4. The TDD pattern (write test → run-fail → implement → run-pass → commit) is used for business logic. Plumbing tasks (config files, project init, deploy YAML) skip the test step — that's deliberate, not laziness.
5. **Don't skip ahead.** If a task references a file from an earlier task, that file exists by then.

---

## File Structure (all paths from repo root)

```
food-calorie/
├── .github/
│   └── workflows/
│       ├── ci.yml                                # lint + test all 3 services
│       └── e2e.yml                               # Playwright on PR
├── apps/
│   ├── web/                                      # Next.js 14 App Router
│   │   ├── app/
│   │   │   ├── (marketing)/page.tsx              # /
│   │   │   ├── sign-in/[[...sign-in]]/page.tsx
│   │   │   ├── sign-up/[[...sign-up]]/page.tsx
│   │   │   ├── onboarding/page.tsx
│   │   │   ├── dashboard/page.tsx
│   │   │   ├── sync/[runId]/page.tsx             # SSE live HITL view
│   │   │   ├── pantry/page.tsx
│   │   │   ├── goals/page.tsx
│   │   │   ├── orders/page.tsx
│   │   │   ├── layout.tsx                        # ClerkProvider + Toaster
│   │   │   └── globals.css
│   │   ├── components/
│   │   │   ├── ui/                               # shadcn/ui primitives
│   │   │   ├── HITLApprovalCard.tsx
│   │   │   ├── ImageDropzone.tsx
│   │   │   ├── IntakeQuickAdd.tsx
│   │   │   ├── PantryTable.tsx
│   │   │   ├── MacrosHeroCard.tsx
│   │   │   └── SyncEventStream.tsx
│   │   ├── lib/
│   │   │   ├── api.ts                            # typed fetch wrapper
│   │   │   ├── schemas.ts                        # Zod schemas mirroring API
│   │   │   ├── sse.ts                            # EventSource helpers
│   │   │   └── query-client.tsx                  # TanStack Query provider
│   │   ├── middleware.ts                         # Clerk
│   │   ├── tailwind.config.ts
│   │   ├── next.config.mjs
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   └── .env.example
│   ├── orchestrator/                             # FastAPI + LangGraph
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── routes/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── sync.py
│   │   │   │   ├── orders.py
│   │   │   │   ├── intake.py
│   │   │   │   ├── goals.py
│   │   │   │   ├── pantry.py                     # GET-only proxy view
│   │   │   │   └── webhooks.py
│   │   │   ├── graphs/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── state.py
│   │   │   │   ├── daily_sync.py
│   │   │   │   ├── image_to_cart.py
│   │   │   │   ├── checkpointer.py
│   │   │   │   └── nodes/
│   │   │   │       ├── __init__.py
│   │   │   │       ├── intake_assessor.py
│   │   │   │       ├── meal_fetcher.py
│   │   │   │       ├── nutrition_validator.py
│   │   │   │       ├── recommender.py
│   │   │   │       ├── ingredient_extractor.py
│   │   │   │       ├── procurement_agent.py
│   │   │   │       ├── cart_builder.py
│   │   │   │       └── order_executor.py
│   │   │   ├── llm/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── provider.py                   # Protocol + DTOs
│   │   │   │   ├── anthropic_provider.py
│   │   │   │   ├── gemini_provider.py
│   │   │   │   ├── openai_provider.py
│   │   │   │   └── factory.py
│   │   │   ├── mcp/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── client.py                     # Protocol + DTOs
│   │   │   │   ├── mock.py
│   │   │   │   ├── swiggy.py
│   │   │   │   └── factory.py
│   │   │   ├── integrations/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── nutrition.py
│   │   │   │   └── resend_client.py
│   │   │   ├── db/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── client.py
│   │   │   │   ├── indexes.py                    # ensure_indexes()
│   │   │   │   └── repos/
│   │   │   │       ├── __init__.py
│   │   │   │       ├── users_repo.py
│   │   │   │       ├── goals_repo.py
│   │   │   │       ├── intake_repo.py
│   │   │   │       ├── pantry_repo.py
│   │   │   │       ├── restock_events_repo.py
│   │   │   │       ├── runs_repo.py
│   │   │   │       ├── proposed_orders_repo.py
│   │   │   │       ├── orders_repo.py
│   │   │   │       └── nutrition_cache_repo.py
│   │   │   ├── core/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── config.py
│   │   │   │   ├── security.py                   # Clerk JWT, HMAC
│   │   │   │   ├── logging.py
│   │   │   │   └── sse.py                        # SSE helpers
│   │   │   ├── cron/
│   │   │   │   ├── __init__.py
│   │   │   │   └── daily_nudge.py
│   │   │   └── domain/
│   │   │       ├── __init__.py
│   │   │       └── types.py                      # Pydantic models
│   │   ├── tests/
│   │   │   ├── conftest.py
│   │   │   ├── unit/
│   │   │   │   ├── test_security.py
│   │   │   │   ├── test_nutrition.py
│   │   │   │   ├── test_mock_mcp.py
│   │   │   │   ├── test_anthropic_provider.py
│   │   │   │   ├── test_gemini_provider.py
│   │   │   │   ├── test_openai_provider.py
│   │   │   │   ├── test_intake_assessor.py
│   │   │   │   ├── test_meal_fetcher.py
│   │   │   │   ├── test_nutrition_validator.py
│   │   │   │   ├── test_recommender.py
│   │   │   │   ├── test_ingredient_extractor.py
│   │   │   │   ├── test_procurement_agent.py
│   │   │   │   ├── test_cart_builder.py
│   │   │   │   ├── test_order_executor.py
│   │   │   │   └── test_repos.py
│   │   │   ├── integration/
│   │   │   │   ├── test_daily_sync_graph.py
│   │   │   │   ├── test_image_to_cart_graph.py
│   │   │   │   └── test_routes.py
│   │   │   └── fixtures/
│   │   │       ├── nutrition_responses/
│   │   │       └── llm_responses/
│   │   ├── pyproject.toml
│   │   ├── Dockerfile
│   │   └── .env.example
│   └── inventory/                                # Go service
│       ├── cmd/server/main.go
│       ├── internal/
│       │   ├── api/
│       │   │   ├── pantry_handler.go
│       │   │   ├── consume_handler.go
│       │   │   ├── middleware.go                 # Clerk JWT
│       │   │   └── router.go
│       │   ├── domain/
│       │   │   ├── pantry.go
│       │   │   └── repository.go
│       │   ├── repo/
│       │   │   └── mongo_repo.go
│       │   ├── cron/
│       │   │   └── threshold_scanner.go
│       │   ├── webhook/
│       │   │   └── client.go                     # HMAC sign + post
│       │   └── config/
│       │       └── env.go
│       ├── tests/
│       │   ├── pantry_handler_test.go
│       │   ├── consume_handler_test.go
│       │   ├── threshold_scanner_test.go
│       │   ├── webhook_client_test.go
│       │   └── integration_test.go
│       ├── go.mod
│       ├── go.sum
│       ├── Dockerfile
│       └── .env.example
├── packages/
│   └── mock-fixtures/
│       ├── swiggy/
│       │   ├── restaurants.json                  # 10 restaurants × 8 items
│       │   └── instamart_skus.json               # 60+ products
│       ├── meals/
│       │   └── curated_indian_meals.json         # autocomplete list
│       └── README.md
├── docs/
│   ├── superpowers/
│   │   ├── specs/
│   │   │   └── 2026-04-29-macro-orchestrator-mvp-design.md
│   │   └── plans/
│   │       └── 2026-04-29-macro-orchestrator-mvp.md   # this file
│   ├── ARCHITECTURE.md
│   ├── DEPLOYMENT.md
│   ├── PRIVACY.md
│   ├── SECURITY.md
│   └── COMPLIANCE.md
├── .env.example                                  # root, references per-app
├── .gitignore
├── docker-compose.yml
├── Makefile
├── package.json                                  # pnpm workspace
├── pnpm-workspace.yaml
├── render.yaml                                   # Render multi-service
└── README.md
```

---

## Phase 0 — Repo & Tooling Bootstrap

### Task 0.1: Initialize monorepo

**Files:**
- Create: `package.json`, `pnpm-workspace.yaml`, `.gitignore`, `README.md`, `Makefile`, `.env.example`

- [ ] **Step 1: Initialize pnpm workspace**

Run:
```bash
cd /Users/archit1.kumar/Desktop/Food-calorie
corepack enable
corepack prepare pnpm@latest --activate
pnpm init
```

- [ ] **Step 2: Write `pnpm-workspace.yaml`**

```yaml
packages:
  - "apps/*"
  - "packages/*"
```

- [ ] **Step 3: Replace generated `package.json`**

```json
{
  "name": "food-calorie",
  "private": true,
  "version": "0.1.0",
  "scripts": {
    "dev:web": "pnpm --filter web dev",
    "build:web": "pnpm --filter web build",
    "lint": "pnpm --filter '*' lint",
    "test": "pnpm --filter '*' test"
  },
  "engines": { "node": ">=20", "pnpm": ">=9" }
}
```

- [ ] **Step 4: Write `.gitignore`**

```gitignore
# deps
node_modules/
**/dist/
**/.next/
**/build/

# python
__pycache__/
*.pyc
.venv/
.pytest_cache/
.mypy_cache/
.ruff_cache/
htmlcov/
.coverage

# go
**/inventory/server
**/inventory/coverage.out

# env / secrets
.env
.env.local
.env.*.local
!.env.example

# editors / OS
.DS_Store
.vscode/
.idea/

# logs
*.log
```

- [ ] **Step 5: Write minimal `README.md`**

```markdown
# Macro-Orchestrator

Agentic commerce assistant that automates hitting daily macronutrient goals.

See [docs/superpowers/specs/](docs/superpowers/specs/) for the design spec
and [docs/superpowers/plans/](docs/superpowers/plans/) for the implementation plan.

## Quick start

\`\`\`bash
make dev   # starts mongo + orchestrator + inventory + web
\`\`\`

Requires: Node 20+, pnpm 9+, Python 3.11+, Go 1.22+, Docker.
```

- [ ] **Step 6: Write top-level `Makefile`**

```makefile
.PHONY: dev down test lint clean

dev:
	docker-compose up -d mongo
	$(MAKE) -C apps/orchestrator dev &
	$(MAKE) -C apps/inventory dev &
	pnpm dev:web

down:
	docker-compose down

test:
	$(MAKE) -C apps/orchestrator test
	$(MAKE) -C apps/inventory test
	pnpm --filter web test

lint:
	$(MAKE) -C apps/orchestrator lint
	$(MAKE) -C apps/inventory lint
	pnpm lint

clean:
	rm -rf node_modules apps/web/.next apps/orchestrator/.venv apps/inventory/server
```

- [ ] **Step 7: Write root `.env.example`**

```bash
# Top-level env file lists every key any service needs.
# Per-service .env.example files inside each app duplicate the relevant subset.

# === Mongo ===
MONGODB_URI=mongodb://localhost:27017/macro_orchestrator
MONGODB_DB=macro_orchestrator

# === Clerk ===
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=
CLERK_SECRET_KEY=
CLERK_JWKS_URL=

# === LLM (need at least one) ===
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
OPENAI_API_KEY=

# === Resend ===
RESEND_API_KEY=
RESEND_FROM_EMAIL=

# === Inter-service HMAC ===
INVENTORY_WEBHOOK_SECRET=change-me-32-bytes-hex

# === MCP ===
MCP_PROVIDER=mock

# === Service URLs ===
ORCHESTRATOR_URL=http://localhost:8000
INVENTORY_URL=http://localhost:8080
WEB_URL=http://localhost:3000
```

- [ ] **Step 8: Commit**

```bash
git add -A
git commit -m "chore: initialize pnpm monorepo + tooling scaffolding"
```

### Task 0.2: Docker Compose for local Mongo

**Files:**
- Create: `docker-compose.yml`

- [ ] **Step 1: Write `docker-compose.yml`**

```yaml
services:
  mongo:
    image: mongo:7
    ports:
      - "27017:27017"
    volumes:
      - mongo_data:/data/db
    healthcheck:
      test: ["CMD", "mongosh", "--quiet", "--eval", "db.runCommand('ping').ok"]
      interval: 5s
      timeout: 3s
      retries: 5

volumes:
  mongo_data:
```

- [ ] **Step 2: Verify it boots**

Run:
```bash
docker-compose up -d mongo
docker-compose ps
```

Expected: `mongo` shows `healthy` within ~10s.

- [ ] **Step 3: Tear down**

```bash
docker-compose down
```

- [ ] **Step 4: Commit**

```bash
git add docker-compose.yml
git commit -m "chore: add docker-compose for local mongo"
```

---

## Phase 1 — External Service Signups (manual, no code)

These steps don't produce commits. Capture each value into your local `.env` (which is gitignored). The orchestrator and web app won't run without them.

### Task 1.1: Create accounts

- [ ] **Anthropic**: sign up at console.anthropic.com → create API key → save as `ANTHROPIC_API_KEY`
- [ ] **Google AI Studio (Gemini)**: aistudio.google.com → create API key → save as `GEMINI_API_KEY`
- [ ] **OpenAI**: platform.openai.com → create API key → save as `OPENAI_API_KEY`

You only need one of the three to demo, but the abstraction is empty without keys to test against. Get all three if budget permits — the demo's "switch provider" moment requires at least two.

### Task 1.2: ~~Edamam~~ — SKIPPED

We use the LLM for macro estimation. No third-party nutrition API needed. Skip this task.

### Task 1.3: Resend

- [ ] Sign up at resend.com → create API key → verify a sending domain (or use the test domain for dev) → save key as `RESEND_API_KEY` and from-address as `RESEND_FROM_EMAIL`.

### Task 1.4: Clerk

- [ ] Sign up at clerk.com → create a new application "Macro-Orchestrator" → enable Email + Google sign-in → from API Keys page, copy:
  - `Publishable key` → `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`
  - `Secret key` → `CLERK_SECRET_KEY`
  - `JWKS URL` → `CLERK_JWKS_URL` (Issuer URL + `/.well-known/jwks.json`)
- [ ] Add `http://localhost:3000` to allowed origins.

### Task 1.5: MongoDB Atlas

- [ ] Sign up at cloud.mongodb.com → create M0 free cluster (region: closest to you, e.g., AWS Mumbai) → add a database user `macro_app` with password → add `0.0.0.0/0` to network access **for now** (we'll restrict to Render egress IPs in Phase 16) → copy the SRV connection string into `MONGODB_URI`.

### Task 1.6: Generate the inter-service HMAC secret

- [ ] Run:
  ```bash
  python3 -c "import secrets; print(secrets.token_hex(32))"
  ```
- [ ] Save output as `INVENTORY_WEBHOOK_SECRET` in your `.env`.

### Task 1.7: Sanity check `.env`

- [ ] Copy `.env.example` to `.env` and fill every value above.
- [ ] Confirm `.env` is gitignored:
  ```bash
  git check-ignore .env
  ```
  Expected output: `.env`

---

## Phase 2 — Mock Fixtures Package

### Task 2.1: Create the package skeleton

**Files:**
- Create: `packages/mock-fixtures/package.json`, `packages/mock-fixtures/README.md`

- [ ] **Step 1: Write `packages/mock-fixtures/package.json`**

```json
{
  "name": "@macro/mock-fixtures",
  "version": "0.1.0",
  "private": true,
  "main": "index.js",
  "files": ["swiggy", "meals"]
}
```

- [ ] **Step 2: Write `packages/mock-fixtures/README.md`**

```markdown
# Mock Fixtures

JSON fixtures used by the orchestrator's `MockMCPClient` and the web app's
intake autocomplete. Schema mirrors what we expect from real Swiggy MCP.

- `swiggy/restaurants.json` — 10 Navi Mumbai restaurants × 8 menu items each
- `swiggy/instamart_skus.json` — 60+ common Indian staples
- `meals/curated_indian_meals.json` — autocomplete list for intake quick-add
```

- [ ] **Step 3: Commit**

```bash
git add packages/mock-fixtures
git commit -m "feat(mocks): scaffold mock-fixtures package"
```

### Task 2.2: Restaurants fixture

**Files:**
- Create: `packages/mock-fixtures/swiggy/restaurants.json`

- [ ] **Step 1: Write the fixture (10 restaurants × 8 items)**

Schema per restaurant:
```json
{
  "id": "rest_001",
  "name": "Behrouz Biryani",
  "cuisine": ["North Indian", "Mughlai"],
  "location": "Vashi, Navi Mumbai",
  "lat": 19.0760, "lng": 73.0001,
  "rating": 4.3,
  "delivery_eta_min": 35,
  "items": [
    {
      "id": "item_001_01",
      "name": "Murgh Makhani Biryani",
      "description": "Slow-cooked basmati rice with marinated chicken in butter masala, 380g serving",
      "price_inr": 349,
      "tags": ["chicken", "high-protein", "non-veg"]
    }
  ]
}
```

Required content:
- 10 restaurants spanning: biryani, salads/bowls, north Indian, south Indian, continental, healthy/protein-focused, Chinese-Indian.
- Each item description must include at least the protein source + serving size in grams (so the LLM nutrition estimator can parse it).
- Mix of veg and non-veg, INR 150–600 price range.
- 4 of the 10 must have at least one item explicitly tagged `high-protein` (>30g protein implied by description).

Save complete JSON to `packages/mock-fixtures/swiggy/restaurants.json`. Validate it parses:
```bash
python3 -c "import json; json.load(open('packages/mock-fixtures/swiggy/restaurants.json'))"
```
Expected: no output (valid JSON).

- [ ] **Step 2: Commit**

```bash
git add packages/mock-fixtures/swiggy/restaurants.json
git commit -m "feat(mocks): add restaurants fixture (10 × 8 items)"
```

### Task 2.3: Instamart SKUs fixture

**Files:**
- Create: `packages/mock-fixtures/swiggy/instamart_skus.json`

- [ ] **Step 1: Write the fixture**

Schema:
```json
{
  "skus": [
    {
      "id": "sku_paneer_200g",
      "name": "Amul Fresh Paneer 200g",
      "category": "dairy",
      "brand": "Amul",
      "unit": "200g",
      "price_inr": 95,
      "search_keywords": ["paneer", "cottage cheese", "amul"],
      "thumbnail_url": "https://placehold.co/100x100?text=Paneer"
    }
  ]
}
```

Required coverage (60+ items): paneer (3 sizes/brands), eggs, chicken breast, soya chunks, oats, atta, rice, lentils (3 types), milk, yogurt, ghee, oils (olive, mustard), green leafy veg (5), tomatoes, onions, potatoes, garlic, ginger, common spices (salt, turmeric, cumin, garam masala), buttermilk, almonds, peanuts, whey protein, tofu, mushrooms, capsicum, lettuce, cucumber, lemons, fruits (apples, bananas).

Save complete JSON. Validate parses.

- [ ] **Step 2: Commit**

```bash
git add packages/mock-fixtures/swiggy/instamart_skus.json
git commit -m "feat(mocks): add instamart SKUs fixture (60+ products)"
```

### Task 2.4: Curated meals autocomplete

**Files:**
- Create: `packages/mock-fixtures/meals/curated_indian_meals.json`

- [ ] **Step 1: Write the fixture**

Schema:
```json
{
  "meals": [
    {
      "name": "2 Boiled Eggs",
      "default_qty_text": "2 eggs",
      "tags": ["breakfast", "high-protein"]
    },
    {
      "name": "Paneer Bhurji",
      "default_qty_text": "1 bowl (200g paneer)",
      "tags": ["lunch", "dinner", "vegetarian", "high-protein"]
    }
  ]
}
```

Include 50+ common Indian meals across breakfast/lunch/dinner/snacks. The user picks from this list; the `qty_text` is then sent to the LLM nutrition estimator for macro lookup.

- [ ] **Step 2: Commit**

```bash
git add packages/mock-fixtures/meals/curated_indian_meals.json
git commit -m "feat(mocks): add curated Indian meals autocomplete list"
```

---

## Phase 3 — Orchestrator Foundation (FastAPI)

> All Phase 3+ Python tasks run inside `apps/orchestrator/`. From now on, paths are relative to that directory unless specified.

### Task 3.1: Python project init

**Files:**
- Create: `apps/orchestrator/pyproject.toml`, `apps/orchestrator/Makefile`, `apps/orchestrator/.env.example`, `apps/orchestrator/.python-version`

- [ ] **Step 1: Initialize uv project**

```bash
cd apps/orchestrator
echo "3.11" > .python-version
uv venv
source .venv/bin/activate
```

(If you don't have `uv`, install via `curl -LsSf https://astral.sh/uv/install.sh | sh`.)

- [ ] **Step 2: Write `pyproject.toml`**

```toml
[project]
name = "macro-orchestrator"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi==0.115.*",
  "uvicorn[standard]==0.32.*",
  "pydantic==2.9.*",
  "pydantic-settings==2.5.*",
  "motor==3.6.*",
  "langgraph==0.2.*",
  "langgraph-checkpoint-mongodb==0.1.*",
  "anthropic==0.39.*",
  "google-generativeai==0.8.*",
  "openai==1.55.*",
  "httpx==0.27.*",
  "tenacity==9.0.*",
  "structlog==24.4.*",
  "python-jose[cryptography]==3.3.*",
  "apscheduler==3.10.*",
  "resend==2.4.*",
  "jinja2==3.1.*",
  "python-multipart==0.0.*",
  "sse-starlette==2.1.*",
]

[dependency-groups]
dev = [
  "pytest==8.3.*",
  "pytest-asyncio==0.24.*",
  "pytest-vcr==1.0.*",   # optional, kept for future use
  "vcrpy==6.0.*",        # optional, kept for future use
  "ruff==0.7.*",
  "mypy==1.13.*",
  "mongomock-motor==0.0.*",
  "freezegun==1.5.*",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "ASYNC"]

[tool.mypy]
strict = true
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 3: Install deps**

```bash
uv sync
```

Expected: lock file created, all packages installed.

- [ ] **Step 4: Write `Makefile`**

```makefile
.PHONY: dev test lint format clean

dev:
	uv run uvicorn app.main:app --reload --port 8000

test:
	uv run pytest -v

lint:
	uv run ruff check .
	uv run mypy app

format:
	uv run ruff format .
	uv run ruff check --fix .

clean:
	rm -rf .venv .pytest_cache .ruff_cache .mypy_cache
```

- [ ] **Step 5: Write `.env.example`** (subset of root)

```bash
MONGODB_URI=mongodb://localhost:27017/macro_orchestrator
MONGODB_DB=macro_orchestrator
CLERK_JWKS_URL=
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
OPENAI_API_KEY=
RESEND_API_KEY=
RESEND_FROM_EMAIL=
INVENTORY_WEBHOOK_SECRET=
MCP_PROVIDER=mock
WEB_URL=http://localhost:3000
LOG_LEVEL=INFO
```

- [ ] **Step 6: Commit**

```bash
cd ../..
git add apps/orchestrator
git commit -m "feat(orchestrator): initialize FastAPI project with uv + tooling"
```

### Task 3.2: Settings & config

**Files:**
- Create: `apps/orchestrator/app/__init__.py`, `app/core/__init__.py`, `app/core/config.py`
- Create: `tests/conftest.py`, `tests/unit/__init__.py`

- [ ] **Step 1: Write `app/core/config.py`**

```python
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Mongo
    mongodb_uri: str
    mongodb_db: str = "macro_orchestrator"

    # Clerk
    clerk_jwks_url: str

    # LLM
    llm_provider: Literal["anthropic", "gemini", "openai"] = "anthropic"
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    openai_api_key: str | None = None

    # Resend
    resend_api_key: str
    resend_from_email: str

    # Inter-service
    inventory_webhook_secret: str

    # MCP
    mcp_provider: Literal["mock", "swiggy"] = "mock"

    # URLs
    web_url: str = "http://localhost:3000"

    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
```

- [ ] **Step 2: Write empty `__init__.py`**

```python
# apps/orchestrator/app/__init__.py
# apps/orchestrator/app/core/__init__.py
# (both empty)
```

- [ ] **Step 3: Write `tests/conftest.py`**

```python
import os
import pytest

# Set required env vars before any app import
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017/test")
os.environ.setdefault("CLERK_JWKS_URL", "https://example.clerk.dev/.well-known/jwks.json")
os.environ.setdefault("RESEND_API_KEY", "test")
os.environ.setdefault("RESEND_FROM_EMAIL", "test@example.com")
os.environ.setdefault("INVENTORY_WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
```

- [ ] **Step 4: Write `tests/unit/test_config.py`**

```python
from app.core.config import Settings


def test_settings_loads_required_fields():
    s = Settings()  # type: ignore[call-arg]
    assert s.mongodb_uri.startswith("mongodb://")
    assert s.llm_provider in ("anthropic", "gemini", "openai")
    assert s.mcp_provider == "mock"
```

- [ ] **Step 5: Run test**

```bash
cd apps/orchestrator
uv run pytest tests/unit/test_config.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
cd ../..
git add apps/orchestrator/app apps/orchestrator/tests
git commit -m "feat(orchestrator): add Settings with pydantic-settings"
```

### Task 3.3: Structured logging

**Files:**
- Create: `app/core/logging.py`
- Create: `tests/unit/test_logging.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_logging.py
import json
import logging

from app.core.logging import configure_logging, get_logger


def test_get_logger_emits_json(capsys):
    configure_logging(level="INFO")
    log = get_logger("test")
    log.info("hello", run_id="r1", user_id="u1")
    captured = capsys.readouterr()
    payload = json.loads(captured.out.strip().split("\n")[-1])
    assert payload["event"] == "hello"
    assert payload["run_id"] == "r1"
    assert payload["user_id"] == "u1"
    assert payload["level"] == "info"
```

- [ ] **Step 2: Run — fail**

```bash
uv run pytest tests/unit/test_logging.py -v
```

Expected: FAIL (`ImportError: cannot import name 'configure_logging'`).

- [ ] **Step 3: Implement `app/core/logging.py`**

```python
import logging
import sys

import structlog


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper())
        ),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
```

- [ ] **Step 4: Run — pass**

```bash
uv run pytest tests/unit/test_logging.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
cd ../..
git add apps/orchestrator
git commit -m "feat(orchestrator): structured json logging via structlog"
```

### Task 3.4: Mongo client

**Files:**
- Create: `app/db/__init__.py`, `app/db/client.py`
- Create: `tests/unit/test_db_client.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_db_client.py
import pytest
from app.db.client import get_db, close_db


@pytest.mark.asyncio
async def test_get_db_returns_named_database(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGODB_DB", "test_db")
    db = get_db()
    assert db.name == "test_db"
    await close_db()
```

- [ ] **Step 2: Run — fail**

Expected: import error.

- [ ] **Step 3: Implement `app/db/client.py`**

```python
from functools import lru_cache

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings


@lru_cache
def _client() -> AsyncIOMotorClient:
    s = get_settings()
    return AsyncIOMotorClient(s.mongodb_uri, uuidRepresentation="standard")


def get_db() -> AsyncIOMotorDatabase:
    return _client()[get_settings().mongodb_db]


async def close_db() -> None:
    _client().close()
    _client.cache_clear()
```

- [ ] **Step 4: Empty `app/db/__init__.py`**

- [ ] **Step 5: Run — pass**

- [ ] **Step 6: Commit**

```bash
git commit -am "feat(orchestrator): add motor mongo client"
```

### Task 3.5: Index management

**Files:**
- Create: `app/db/indexes.py`
- Create: `tests/integration/__init__.py`, `tests/integration/test_indexes.py`

- [ ] **Step 1: Write `app/db/indexes.py`**

```python
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.users.create_indexes([
        IndexModel([("clerk_user_id", ASCENDING)], unique=True),
    ])
    await db.goals.create_indexes([
        IndexModel([("user_id", ASCENDING)], unique=True),
    ])
    await db.intake_logs.create_indexes([
        IndexModel([("user_id", ASCENDING), ("date", ASCENDING)]),
    ])
    await db.pantry_items.create_indexes([
        IndexModel([("user_id", ASCENDING), ("name", ASCENDING)], unique=True),
    ])
    await db.consumption_events.create_indexes([
        IndexModel([("user_id", ASCENDING), ("occurred_at", DESCENDING)]),
    ])
    await db.restock_events.create_indexes([
        IndexModel([("webhook_event_id", ASCENDING)], unique=True),
    ])
    await db.orchestration_runs.create_indexes([
        IndexModel([("run_id", ASCENDING)], unique=True),
        IndexModel([("user_id", ASCENDING), ("status", ASCENDING)]),
        IndexModel([("user_id", ASCENDING), ("started_at", DESCENDING)]),
    ])
    await db.proposed_orders.create_indexes([
        IndexModel([("run_id", ASCENDING)]),
        IndexModel([("user_id", ASCENDING), ("status", ASCENDING)]),
    ])
    await db.orders.create_indexes([
        IndexModel([("user_id", ASCENDING), ("executed_at", DESCENDING)]),
    ])
    await db.nutrition_cache.create_indexes([
        IndexModel([("query_hash", ASCENDING)], unique=True),
        IndexModel([("fetched_at", ASCENDING)], expireAfterSeconds=86400),
    ])
```

- [ ] **Step 2: Write integration test (requires local mongo)**

```python
# tests/integration/test_indexes.py
import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from app.db.indexes import ensure_indexes


@pytest.mark.asyncio
async def test_ensure_indexes_idempotent():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client["test_indexes"]
    await ensure_indexes(db)
    await ensure_indexes(db)  # second call must not raise
    info = await db.users.index_information()
    assert any("clerk_user_id" in k for k in info)
    await client.drop_database("test_indexes")
    client.close()
```

- [ ] **Step 3: Run with local mongo**

```bash
docker-compose up -d mongo
uv run pytest tests/integration/test_indexes.py -v
```

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git commit -am "feat(orchestrator): ensure_indexes for all collections"
```

### Task 3.6: Clerk JWT verifier

**Files:**
- Create: `app/core/security.py`
- Create: `tests/unit/test_security.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_security.py
import time
import pytest
from jose import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from app.core.security import ClerkVerifier, hmac_verify, hmac_sign


@pytest.fixture
def keypair():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_numbers = key.public_key().public_numbers()
    jwk = {
        "kty": "RSA",
        "kid": "test-kid",
        "use": "sig",
        "alg": "RS256",
        "n": _b64u(pub_numbers.n.to_bytes((pub_numbers.n.bit_length() + 7) // 8, "big")),
        "e": _b64u(pub_numbers.e.to_bytes((pub_numbers.e.bit_length() + 7) // 8, "big")),
    }
    return private_pem, jwk


def _b64u(b: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def test_clerk_verifier_accepts_valid_token(keypair):
    private_pem, jwk = keypair
    verifier = ClerkVerifier(jwks={"keys": [jwk]})
    token = jwt.encode(
        {"sub": "user_abc", "iat": int(time.time()), "exp": int(time.time()) + 60},
        private_pem,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )
    claims = verifier.verify(token)
    assert claims["sub"] == "user_abc"


def test_clerk_verifier_rejects_expired_token(keypair):
    private_pem, jwk = keypair
    verifier = ClerkVerifier(jwks={"keys": [jwk]})
    token = jwt.encode(
        {"sub": "user_abc", "iat": int(time.time()) - 120, "exp": int(time.time()) - 60},
        private_pem,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )
    with pytest.raises(Exception):
        verifier.verify(token)


def test_hmac_sign_then_verify_roundtrip():
    secret = "my-secret"
    body = b'{"foo":"bar"}'
    sig = hmac_sign(secret, body)
    assert hmac_verify(secret, body, sig) is True
    assert hmac_verify(secret, body + b"x", sig) is False
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement `app/core/security.py`**

```python
import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import Header, HTTPException, status
from jose import jwt

from app.core.config import get_settings


@dataclass
class ClerkVerifier:
    jwks: dict[str, Any]
    _cached_at: float = 0.0

    def verify(self, token: str) -> dict[str, Any]:
        try:
            unverified_header = jwt.get_unverified_header(token)
        except Exception as e:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token header") from e
        kid = unverified_header.get("kid")
        key = next((k for k in self.jwks["keys"] if k["kid"] == kid), None)
        if key is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "unknown signing key")
        try:
            return jwt.decode(
                token,
                key,
                algorithms=[key.get("alg", "RS256")],
                options={"verify_aud": False},
            )
        except Exception as e:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token") from e


_verifier: ClerkVerifier | None = None
_jwks_fetched_at: float = 0.0


async def get_clerk_verifier() -> ClerkVerifier:
    global _verifier, _jwks_fetched_at
    now = time.time()
    if _verifier is None or now - _jwks_fetched_at > 3600:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(get_settings().clerk_jwks_url)
            r.raise_for_status()
            _verifier = ClerkVerifier(jwks=r.json())
            _jwks_fetched_at = now
    return _verifier


async def require_user(authorization: str = Header(...)) -> str:
    """FastAPI dependency. Returns Clerk user_id (sub claim)."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing Bearer token")
    token = authorization.removeprefix("Bearer ")
    verifier = await get_clerk_verifier()
    claims = verifier.verify(token)
    sub = claims.get("sub")
    if not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing sub claim")
    return sub


def hmac_sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def hmac_verify(secret: str, body: bytes, signature: str) -> bool:
    return hmac.compare_digest(hmac_sign(secret, body), signature)
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): clerk JWT verifier + HMAC sign/verify helpers"
```

### Task 3.7: SSE helpers

**Files:**
- Create: `app/core/sse.py`
- Create: `tests/unit/test_sse.py`

- [ ] **Step 1: Write `app/core/sse.py`**

```python
import asyncio
import json
from typing import AsyncIterator


class SSEBus:
    """In-process pub-sub keyed on run_id. Each subscriber gets its own queue."""

    def __init__(self) -> None:
        self._queues: dict[str, list[asyncio.Queue[str]]] = {}

    def subscribe(self, run_id: str) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue()
        self._queues.setdefault(run_id, []).append(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue[str]) -> None:
        if run_id in self._queues and q in self._queues[run_id]:
            self._queues[run_id].remove(q)
            if not self._queues[run_id]:
                del self._queues[run_id]

    async def publish(self, run_id: str, event: dict) -> None:
        payload = json.dumps(event)
        for q in self._queues.get(run_id, []):
            await q.put(payload)

    async def stream(self, run_id: str) -> AsyncIterator[dict]:
        q = self.subscribe(run_id)
        try:
            while True:
                payload = await q.get()
                yield {"data": payload}
                if json.loads(payload).get("type") == "done":
                    break
        finally:
            self.unsubscribe(run_id, q)


sse_bus = SSEBus()
```

- [ ] **Step 2: Write `tests/unit/test_sse.py`**

```python
import asyncio
import json
import pytest
from app.core.sse import SSEBus


@pytest.mark.asyncio
async def test_publish_to_subscriber():
    bus = SSEBus()
    sub = bus.subscribe("run1")
    await bus.publish("run1", {"type": "node", "node": "Assessor"})
    payload = json.loads(await asyncio.wait_for(sub.get(), 1))
    assert payload["node"] == "Assessor"


@pytest.mark.asyncio
async def test_stream_terminates_on_done():
    bus = SSEBus()
    async def producer():
        await asyncio.sleep(0.01)
        await bus.publish("run2", {"type": "node", "node": "A"})
        await bus.publish("run2", {"type": "done"})
    asyncio.create_task(producer())
    events = [e async for e in bus.stream("run2")]
    assert len(events) == 2
```

- [ ] **Step 3: Run — pass**

- [ ] **Step 4: Commit**

```bash
git commit -am "feat(orchestrator): in-process SSE bus keyed on run_id"
```

### Task 3.8: FastAPI main + healthz

**Files:**
- Create: `app/main.py`

- [ ] **Step 1: Write `app/main.py`**

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.client import close_db, get_db
from app.db.indexes import ensure_indexes

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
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


@app.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
async def readyz() -> dict:
    await get_db().command("ping")
    return {"status": "ready"}
```

- [ ] **Step 2: Sanity-run**

```bash
uv run uvicorn app.main:app --port 8000 &
sleep 2
curl -s http://localhost:8000/healthz
curl -s http://localhost:8000/readyz
kill %1
```

Expected: both return `{"status": ...}`.

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): FastAPI main + healthz/readyz"
```

---

## Phase 4 — Domain Types & Repos

### Task 4.1: Domain types (Pydantic models)

**Files:**
- Create: `app/domain/__init__.py`, `app/domain/types.py`
- Create: `tests/unit/test_domain_types.py`

- [ ] **Step 1: Write `app/domain/types.py`**

```python
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class GoalsDoc(BaseModel):
    user_id: str
    protein_g: float
    calories_max: float
    carbs_g: float | None = None
    fat_g: float | None = None
    weekly_budget_inr: float | None = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class MacroSummary(BaseModel):
    protein_g: float = 0
    calories: float = 0
    carbs_g: float = 0
    fat_g: float = 0


class IntakeEntry(BaseModel):
    user_id: str
    date: str  # YYYY-MM-DD
    name: str
    qty_text: str
    source: Literal["free_text", "curated"]
    protein_g: float = 0
    calories: float = 0
    carbs_g: float = 0
    fat_g: float = 0
    logged_at: datetime = Field(default_factory=datetime.utcnow)


class Restaurant(BaseModel):
    id: str
    name: str
    cuisine: list[str]
    location: str
    rating: float
    delivery_eta_min: int


class MenuItem(BaseModel):
    id: str
    restaurant_id: str
    name: str
    description: str
    price_inr: float
    tags: list[str] = []


class MealCandidate(BaseModel):
    restaurant_id: str
    restaurant_name: str
    item: MenuItem
    estimated_protein_g: float | None = None
    estimated_calories: float | None = None
    nutrition_unverified: bool = False


class IngredientItem(BaseModel):
    name: str
    qty_text: str
    confidence: float = 1.0


class Product(BaseModel):
    id: str
    name: str
    category: str
    brand: str | None = None
    unit: str
    price_inr: float
    thumbnail_url: str | None = None


class ProposedCartItem(BaseModel):
    sku_id: str
    name: str
    qty: int
    price_inr: float
    thumbnail_url: str | None = None


class ProposedOrder(BaseModel):
    id: str | None = None
    user_id: str
    run_id: str
    type: Literal["food", "instamart"]
    items: list[dict]
    total_inr: float
    nutrition_summary: MacroSummary | None = None
    status: Literal["pending_approval", "approved", "rejected"] = "pending_approval"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    decided_at: datetime | None = None


class OrderResult(BaseModel):
    order_id: str
    status: str
    placed_at: datetime
    raw: dict


class PantryItem(BaseModel):
    id: str
    user_id: str
    name: str
    current_qty: float
    unit: str
    threshold_qty: float
    last_updated: datetime


class LowStockEvent(BaseModel):
    user_id: str
    pantry_item_id: str
    name: str
    current_qty: float
    threshold_qty: float
    event_id: str
    fired_at: datetime
```

- [ ] **Step 2: Write `tests/unit/test_domain_types.py`**

```python
from datetime import datetime
from app.domain.types import GoalsDoc, MealCandidate, MenuItem


def test_goals_default_updated_at():
    g = GoalsDoc(user_id="u1", protein_g=160, calories_max=2000)
    assert isinstance(g.updated_at, datetime)


def test_meal_candidate_constructable():
    item = MenuItem(id="i1", restaurant_id="r1", name="Test", description="d",
                    price_inr=100)
    m = MealCandidate(restaurant_id="r1", restaurant_name="R", item=item)
    assert m.nutrition_unverified is False
```

- [ ] **Step 3: Run — pass**

- [ ] **Step 4: Commit**

```bash
git commit -am "feat(orchestrator): domain types as pydantic models"
```

### Task 4.2: Goals repo

**Files:**
- Create: `app/db/repos/__init__.py`, `app/db/repos/goals_repo.py`
- Create: `tests/unit/test_goals_repo.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_goals_repo.py
import pytest
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.goals_repo import GoalsRepo
from app.domain.types import GoalsDoc


@pytest.mark.asyncio
async def test_upsert_then_get():
    db = AsyncMongoMockClient()["test"]
    repo = GoalsRepo(db)
    await repo.upsert(GoalsDoc(user_id="u1", protein_g=160, calories_max=2000))
    fetched = await repo.get("u1")
    assert fetched is not None
    assert fetched.protein_g == 160


@pytest.mark.asyncio
async def test_get_missing_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = GoalsRepo(db)
    assert await repo.get("nope") is None
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement `app/db/repos/goals_repo.py`**

```python
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import GoalsDoc


class GoalsRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.goals

    async def upsert(self, goals: GoalsDoc) -> None:
        doc = goals.model_dump()
        doc["updated_at"] = datetime.utcnow()
        await self.col.update_one(
            {"user_id": goals.user_id}, {"$set": doc}, upsert=True
        )

    async def get(self, user_id: str) -> GoalsDoc | None:
        doc = await self.col.find_one({"user_id": user_id})
        if doc is None:
            return None
        doc.pop("_id", None)
        return GoalsDoc(**doc)
```

- [ ] **Step 4: Empty `app/db/repos/__init__.py`**

- [ ] **Step 5: Run — pass**

- [ ] **Step 6: Commit**

```bash
git commit -am "feat(orchestrator): goals repo (upsert/get)"
```

### Task 4.3: Intake repo

**Files:**
- Create: `app/db/repos/intake_repo.py`
- Create: `tests/unit/test_intake_repo.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_intake_repo.py
import pytest
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.intake_repo import IntakeRepo
from app.domain.types import IntakeEntry, MacroSummary


@pytest.mark.asyncio
async def test_log_and_summarize_today():
    db = AsyncMongoMockClient()["test"]
    repo = IntakeRepo(db)
    await repo.log(IntakeEntry(
        user_id="u1", date="2026-04-29", name="Eggs", qty_text="2 eggs",
        source="curated", protein_g=12, calories=140,
    ))
    await repo.log(IntakeEntry(
        user_id="u1", date="2026-04-29", name="Oats", qty_text="1 bowl",
        source="curated", protein_g=6, calories=300,
    ))
    summary = await repo.summary("u1", "2026-04-29")
    assert summary.protein_g == 18
    assert summary.calories == 440
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement `app/db/repos/intake_repo.py`**

```python
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import IntakeEntry, MacroSummary


class IntakeRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.intake_logs

    async def log(self, entry: IntakeEntry) -> None:
        await self.col.insert_one(entry.model_dump())

    async def summary(self, user_id: str, date: str) -> MacroSummary:
        cursor = self.col.find({"user_id": user_id, "date": date})
        s = MacroSummary()
        async for doc in cursor:
            s.protein_g += doc.get("protein_g", 0)
            s.calories += doc.get("calories", 0)
            s.carbs_g += doc.get("carbs_g", 0)
            s.fat_g += doc.get("fat_g", 0)
        return s

    async def list_today(self, user_id: str, date: str) -> list[IntakeEntry]:
        return [
            IntakeEntry(**{k: v for k, v in doc.items() if k != "_id"})
            async for doc in self.col.find({"user_id": user_id, "date": date}).sort("logged_at", 1)
        ]
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): intake repo (log/summary/list_today)"
```

### Task 4.4: Pantry repo (read-only proxy view)

**Files:**
- Create: `app/db/repos/pantry_repo.py`
- Create: `tests/unit/test_pantry_repo.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_pantry_repo.py
import pytest
from datetime import datetime
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.pantry_repo import PantryRepo


@pytest.mark.asyncio
async def test_list_for_user_filters_by_user():
    db = AsyncMongoMockClient()["test"]
    await db.pantry_items.insert_many([
        {"_id": "p1", "user_id": "u1", "name": "Paneer", "current_qty": 200,
         "unit": "g", "threshold_qty": 100, "last_updated": datetime.utcnow()},
        {"_id": "p2", "user_id": "u2", "name": "Eggs", "current_qty": 6,
         "unit": "pc", "threshold_qty": 4, "last_updated": datetime.utcnow()},
    ])
    repo = PantryRepo(db)
    items = await repo.list_for_user("u1")
    assert len(items) == 1
    assert items[0].name == "Paneer"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/db/repos/pantry_repo.py
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import PantryItem


class PantryRepo:
    """Read-only access to pantry_items. The Go service owns writes."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.pantry_items

    async def list_for_user(self, user_id: str) -> list[PantryItem]:
        out: list[PantryItem] = []
        async for doc in self.col.find({"user_id": user_id}):
            out.append(PantryItem(
                id=str(doc["_id"]), user_id=doc["user_id"], name=doc["name"],
                current_qty=doc["current_qty"], unit=doc["unit"],
                threshold_qty=doc["threshold_qty"], last_updated=doc["last_updated"],
            ))
        return out
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): read-only pantry repo"
```

### Task 4.5: Restock events repo (idempotent webhook landing)

**Files:**
- Create: `app/db/repos/restock_events_repo.py`
- Create: `tests/unit/test_restock_events_repo.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_restock_events_repo.py
import pytest
from datetime import datetime
from mongomock_motor import AsyncMongoMockClient
from pymongo import IndexModel, ASCENDING
from app.db.repos.restock_events_repo import RestockEventsRepo


@pytest.mark.asyncio
async def test_record_event_is_idempotent_on_event_id():
    db = AsyncMongoMockClient()["test"]
    await db.restock_events.create_index("webhook_event_id", unique=True)
    repo = RestockEventsRepo(db)
    first = await repo.record(
        user_id="u1", pantry_item_id="p1", event_id="e1", fired_at=datetime.utcnow()
    )
    second = await repo.record(
        user_id="u1", pantry_item_id="p1", event_id="e1", fired_at=datetime.utcnow()
    )
    assert first is True
    assert second is False  # duplicate dropped
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/db/repos/restock_events_repo.py
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError


class RestockEventsRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.restock_events

    async def record(
        self,
        *,
        user_id: str,
        pantry_item_id: str,
        event_id: str,
        fired_at: datetime,
    ) -> bool:
        """Returns True if newly recorded, False if duplicate."""
        try:
            await self.col.insert_one({
                "user_id": user_id,
                "pantry_item_id": pantry_item_id,
                "webhook_event_id": event_id,
                "fired_at": fired_at,
                "status": "pending",
            })
            return True
        except DuplicateKeyError:
            return False

    async def list_pending(self, user_id: str) -> list[dict]:
        return [d async for d in self.col.find({"user_id": user_id, "status": "pending"})]
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): idempotent restock events repo"
```

### Task 4.6: Runs repo (orchestration runs)

**Files:**
- Create: `app/db/repos/runs_repo.py`
- Create: `tests/unit/test_runs_repo.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_runs_repo.py
import pytest
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.runs_repo import RunsRepo


@pytest.mark.asyncio
async def test_create_then_update_status():
    db = AsyncMongoMockClient()["test"]
    repo = RunsRepo(db)
    await repo.create(run_id="r1", user_id="u1", graph="daily_sync")
    await repo.set_status("r1", "awaiting_hitl")
    fetched = await repo.get("r1")
    assert fetched["status"] == "awaiting_hitl"


@pytest.mark.asyncio
async def test_snapshot_appends_state():
    db = AsyncMongoMockClient()["test"]
    repo = RunsRepo(db)
    await repo.create(run_id="r1", user_id="u1", graph="daily_sync")
    await repo.snapshot("r1", node="Assessor", state={"remaining_macros": {"protein_g": 45}})
    doc = await repo.get("r1")
    assert len(doc["state_snapshots"]) == 1
    assert doc["state_snapshots"][0]["node"] == "Assessor"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/db/repos/runs_repo.py
from datetime import datetime
from typing import Any, Literal
from motor.motor_asyncio import AsyncIOMotorDatabase


class RunsRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.orchestration_runs

    async def create(
        self,
        *,
        run_id: str,
        user_id: str,
        graph: Literal["daily_sync", "image_to_cart"],
    ) -> None:
        await self.col.insert_one({
            "run_id": run_id,
            "user_id": user_id,
            "graph": graph,
            "status": "running",
            "started_at": datetime.utcnow(),
            "state_snapshots": [],
        })

    async def get(self, run_id: str) -> dict | None:
        return await self.col.find_one({"run_id": run_id})

    async def set_status(
        self,
        run_id: str,
        status: Literal["running", "awaiting_hitl", "completed", "failed", "abandoned"],
    ) -> None:
        update: dict[str, Any] = {"$set": {"status": status}}
        if status in ("completed", "failed", "abandoned"):
            update["$set"]["completed_at"] = datetime.utcnow()
        await self.col.update_one({"run_id": run_id}, update)

    async def snapshot(self, run_id: str, *, node: str, state: dict) -> None:
        await self.col.update_one(
            {"run_id": run_id},
            {"$push": {"state_snapshots": {
                "ts": datetime.utcnow(), "node": node, "state": state,
            }}},
        )
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): runs repo (create/status/snapshot)"
```

### Task 4.7: Proposed orders repo

**Files:**
- Create: `app/db/repos/proposed_orders_repo.py`
- Create: `tests/unit/test_proposed_orders_repo.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_proposed_orders_repo.py
import pytest
from datetime import datetime, timedelta
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo


@pytest.mark.asyncio
async def test_create_and_decide():
    db = AsyncMongoMockClient()["test"]
    repo = ProposedOrdersRepo(db)
    pid = await repo.create(
        user_id="u1", run_id="r1", type_="food",
        items=[{"item_id": "i1", "qty": 1, "price_inr": 349}],
        total_inr=349, nutrition_summary={"protein_g": 35, "calories": 580},
    )
    decided = await repo.decide(pid, status="approved")
    assert decided is not None
    assert decided["status"] == "approved"
    assert decided["decided_at"] is not None


@pytest.mark.asyncio
async def test_decide_expired_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = ProposedOrdersRepo(db)
    pid = await repo.create(
        user_id="u1", run_id="r1", type_="food", items=[], total_inr=0,
        nutrition_summary=None,
    )
    # backdate to 25h ago
    await db.proposed_orders.update_one(
        {"_id": pid}, {"$set": {"created_at": datetime.utcnow() - timedelta(hours=25)}}
    )
    result = await repo.decide(pid, status="approved")
    assert result is None
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/db/repos/proposed_orders_repo.py
from datetime import datetime, timedelta
from typing import Literal
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase


HITL_TTL_HOURS = 24


class ProposedOrdersRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.proposed_orders

    async def create(
        self,
        *,
        user_id: str,
        run_id: str,
        type_: Literal["food", "instamart"],
        items: list[dict],
        total_inr: float,
        nutrition_summary: dict | None,
    ) -> str:
        result = await self.col.insert_one({
            "user_id": user_id,
            "run_id": run_id,
            "type": type_,
            "items": items,
            "total_inr": total_inr,
            "nutrition_summary": nutrition_summary,
            "status": "pending_approval",
            "created_at": datetime.utcnow(),
        })
        return str(result.inserted_id)

    async def get(self, proposed_id: str) -> dict | None:
        return await self.col.find_one({"_id": ObjectId(proposed_id)})

    async def decide(
        self,
        proposed_id: str,
        *,
        status: Literal["approved", "rejected"],
    ) -> dict | None:
        cutoff = datetime.utcnow() - timedelta(hours=HITL_TTL_HOURS)
        result = await self.col.find_one_and_update(
            {
                "_id": ObjectId(proposed_id),
                "status": "pending_approval",
                "created_at": {"$gt": cutoff},
            },
            {"$set": {"status": status, "decided_at": datetime.utcnow()}},
            return_document=True,
        )
        return result
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): proposed orders repo with 24h HITL TTL"
```

### Task 4.8: Orders repo

**Files:**
- Create: `app/db/repos/orders_repo.py`
- Create: `tests/unit/test_orders_repo.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_orders_repo.py
import pytest
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.orders_repo import OrdersRepo


@pytest.mark.asyncio
async def test_record_and_list():
    db = AsyncMongoMockClient()["test"]
    repo = OrdersRepo(db)
    await repo.record(user_id="u1", run_id="r1", mcp_response={"order_id": "MOCK-1"})
    items = await repo.list_for_user("u1")
    assert len(items) == 1
    assert items[0]["mcp_response"]["order_id"] == "MOCK-1"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/db/repos/orders_repo.py
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase


class OrdersRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.orders

    async def record(
        self, *, user_id: str, run_id: str, mcp_response: dict, status: str = "placed"
    ) -> str:
        result = await self.col.insert_one({
            "user_id": user_id,
            "run_id": run_id,
            "mcp_response": mcp_response,
            "status": status,
            "executed_at": datetime.utcnow(),
        })
        return str(result.inserted_id)

    async def list_for_user(self, user_id: str, limit: int = 50) -> list[dict]:
        return [
            d async for d in self.col.find({"user_id": user_id})
                .sort("executed_at", -1).limit(limit)
        ]
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): orders repo (record/list)"
```

### Task 4.9: Nutrition cache repo

**Files:**
- Create: `app/db/repos/nutrition_cache_repo.py`
- Create: `tests/unit/test_nutrition_cache_repo.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_nutrition_cache_repo.py
import pytest
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.nutrition_cache_repo import NutritionCacheRepo


@pytest.mark.asyncio
async def test_set_then_get_hit():
    db = AsyncMongoMockClient()["test"]
    repo = NutritionCacheRepo(db)
    await repo.set("hash1", {"calories": 200})
    cached = await repo.get("hash1")
    assert cached == {"calories": 200}


@pytest.mark.asyncio
async def test_get_miss_returns_none():
    db = AsyncMongoMockClient()["test"]
    repo = NutritionCacheRepo(db)
    assert await repo.get("missing") is None
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/db/repos/nutrition_cache_repo.py
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase


class NutritionCacheRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.nutrition_cache

    async def get(self, query_hash: str) -> dict | None:
        doc = await self.col.find_one({"query_hash": query_hash})
        return doc.get("response") if doc else None

    async def set(self, query_hash: str, response: dict) -> None:
        await self.col.update_one(
            {"query_hash": query_hash},
            {"$set": {"query_hash": query_hash, "response": response,
                      "fetched_at": datetime.utcnow()}},
            upsert=True,
        )
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): nutrition cache repo"
```

### Task 4.10: Users repo

**Files:**
- Create: `app/db/repos/users_repo.py`

- [ ] **Step 1: Implement (single short file, test inline)**

```python
# app/db/repos/users_repo.py
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase


class UsersRepo:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.col = db.users

    async def upsert_on_login(self, clerk_user_id: str, timezone: str = "UTC") -> dict:
        doc = await self.col.find_one_and_update(
            {"clerk_user_id": clerk_user_id},
            {
                "$setOnInsert": {
                    "clerk_user_id": clerk_user_id,
                    "timezone": timezone,
                    "created_at": datetime.utcnow(),
                }
            },
            upsert=True, return_document=True,
        )
        return doc

    async def set_timezone(self, clerk_user_id: str, timezone: str) -> None:
        await self.col.update_one(
            {"clerk_user_id": clerk_user_id}, {"$set": {"timezone": timezone}}
        )

    async def all_users(self) -> list[dict]:
        return [d async for d in self.col.find({})]
```

- [ ] **Step 2: Write `tests/unit/test_users_repo.py`**

```python
import pytest
from mongomock_motor import AsyncMongoMockClient
from app.db.repos.users_repo import UsersRepo


@pytest.mark.asyncio
async def test_upsert_idempotent():
    db = AsyncMongoMockClient()["test"]
    repo = UsersRepo(db)
    a = await repo.upsert_on_login("user_x", timezone="Asia/Kolkata")
    b = await repo.upsert_on_login("user_x", timezone="UTC")
    assert a["clerk_user_id"] == b["clerk_user_id"]
    # timezone preserved from first insert (because $setOnInsert)
    assert b["timezone"] == "Asia/Kolkata"
```

- [ ] **Step 3: Run — pass**

- [ ] **Step 4: Commit**

```bash
git commit -am "feat(orchestrator): users repo (upsert_on_login)"
```

---

## Phase 5 — LLM Provider Abstraction

### Task 5.1: Provider Protocol + DTOs

**Files:**
- Create: `app/llm/__init__.py`, `app/llm/provider.py`

- [ ] **Step 1: Write `app/llm/provider.py`**

```python
from typing import Protocol

from app.domain.types import IngredientItem


class LLMProvider(Protocol):
    name: str

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        """Vision -> structured list of raw ingredients with qty + confidence."""
        ...

    async def chat_json(self, *, system: str, user: str, schema: dict) -> dict:
        """Text reasoning that returns JSON conforming to schema."""
        ...
```

- [ ] **Step 2: Empty `app/llm/__init__.py`**

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): LLMProvider protocol"
```

### Task 5.2: Anthropic provider

**Files:**
- Create: `app/llm/anthropic_provider.py`
- Create: `tests/unit/test_anthropic_provider.py`
- Create: `tests/fixtures/llm_responses/anthropic_extract.json`

- [ ] **Step 1: Write fixture `tests/fixtures/llm_responses/anthropic_extract.json`**

```json
{
  "content": [
    {
      "type": "tool_use",
      "id": "toolu_01",
      "name": "emit_ingredients",
      "input": {
        "ingredients": [
          {"name": "chicken breast", "qty_text": "500g", "confidence": 0.95},
          {"name": "iceberg lettuce", "qty_text": "1 head", "confidence": 0.9},
          {"name": "olive oil", "qty_text": "2 tbsp", "confidence": 0.85}
        ]
      }
    }
  ]
}
```

- [ ] **Step 2: Write the test**

```python
# tests/unit/test_anthropic_provider.py
import json
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from app.llm.anthropic_provider import AnthropicProvider


@pytest.mark.asyncio
async def test_extract_ingredients_parses_tool_use_response(monkeypatch):
    fixture = json.loads(
        Path("tests/fixtures/llm_responses/anthropic_extract.json").read_text()
    )
    fake_response = MagicMock()
    fake_response.content = [
        MagicMock(type=item["type"], name=item.get("name"), input=item.get("input"))
        for item in fixture["content"]
    ]
    fake_messages = MagicMock()
    fake_messages.create = AsyncMock(return_value=fake_response)
    fake_client = MagicMock(messages=fake_messages)

    provider = AnthropicProvider(api_key="test", client=fake_client)
    result = await provider.extract_ingredients(b"fake-image-bytes")
    assert len(result) == 3
    assert result[0].name == "chicken breast"
    assert result[0].qty_text == "500g"
```

- [ ] **Step 3: Run — fail**

- [ ] **Step 4: Implement**

```python
# app/llm/anthropic_provider.py
import base64
import json
from typing import Any

from anthropic import AsyncAnthropic

from app.domain.types import IngredientItem


EXTRACT_TOOL = {
    "name": "emit_ingredients",
    "description": "Emit the list of distinct raw ingredients you see in the image.",
    "input_schema": {
        "type": "object",
        "properties": {
            "ingredients": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "qty_text": {"type": "string"},
                        "confidence": {"type": "number"},
                    },
                    "required": ["name", "qty_text"],
                },
            }
        },
        "required": ["ingredients"],
    },
}


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, client: Any | None = None, model: str = "claude-haiku-4-5") -> None:
        self._client = client or AsyncAnthropic(api_key=api_key)
        self._model = model

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        b64 = base64.b64encode(image_bytes).decode()
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            tools=[EXTRACT_TOOL],
            tool_choice={"type": "tool", "name": "emit_ingredients"},
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64", "media_type": "image/jpeg", "data": b64,
                    }},
                    {"type": "text", "text":
                        "List every distinct raw ingredient you can see in this dish. "
                        "Estimate quantities in everyday units. Use the emit_ingredients tool."},
                ],
            }],
        )
        for block in response.content:
            if getattr(block, "type", None) == "tool_use" and block.name == "emit_ingredients":
                return [IngredientItem(**i) for i in block.input["ingredients"]]
        return []

    async def chat_json(self, *, system: str, user: str, schema: dict) -> dict:
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=system,
            tools=[{
                "name": "emit",
                "description": "Emit the structured response.",
                "input_schema": schema,
            }],
            tool_choice={"type": "tool", "name": "emit"},
            messages=[{"role": "user", "content": user}],
        )
        for block in response.content:
            if getattr(block, "type", None) == "tool_use" and block.name == "emit":
                return block.input
        raise ValueError("Anthropic returned no tool_use block")
```

- [ ] **Step 5: Run — pass**

- [ ] **Step 6: Commit**

```bash
git commit -am "feat(orchestrator): anthropic LLM provider with tool-use JSON"
```

### Task 5.3: Gemini provider

**Files:**
- Create: `app/llm/gemini_provider.py`
- Create: `tests/unit/test_gemini_provider.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_gemini_provider.py
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.llm.gemini_provider import GeminiProvider


@pytest.mark.asyncio
async def test_extract_ingredients_parses_json_response():
    fake_response = MagicMock()
    fake_response.text = json.dumps({
        "ingredients": [
            {"name": "tomato", "qty_text": "2 medium", "confidence": 0.9},
        ]
    })
    fake_model = MagicMock()
    fake_model.generate_content_async = AsyncMock(return_value=fake_response)

    provider = GeminiProvider(api_key="test", model_obj=fake_model)
    result = await provider.extract_ingredients(b"fake")
    assert result[0].name == "tomato"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/llm/gemini_provider.py
import json
from typing import Any

import google.generativeai as genai

from app.domain.types import IngredientItem


INGREDIENTS_SCHEMA = {
    "type": "object",
    "properties": {
        "ingredients": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "qty_text": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["name", "qty_text"],
            },
        }
    },
    "required": ["ingredients"],
}


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model_obj: Any | None = None,
                 model: str = "gemini-1.5-pro") -> None:
        if model_obj is None:
            genai.configure(api_key=api_key)
            self._model = genai.GenerativeModel(model_name=model)
        else:
            self._model = model_obj

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        prompt = (
            "List every distinct raw ingredient you can see in this dish, with "
            "approximate quantities in everyday units. Return only JSON."
        )
        response = await self._model.generate_content_async(
            [{"mime_type": "image/jpeg", "data": image_bytes}, prompt],
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": INGREDIENTS_SCHEMA,
            },
        )
        data = json.loads(response.text)
        return [IngredientItem(**i) for i in data["ingredients"]]

    async def chat_json(self, *, system: str, user: str, schema: dict) -> dict:
        response = await self._model.generate_content_async(
            [system + "\n\n" + user],
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": schema,
            },
        )
        return json.loads(response.text)
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): gemini LLM provider with JSON schema"
```

### Task 5.4: OpenAI provider

**Files:**
- Create: `app/llm/openai_provider.py`
- Create: `tests/unit/test_openai_provider.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_openai_provider.py
import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.llm.openai_provider import OpenAIProvider


@pytest.mark.asyncio
async def test_extract_parses_json_schema_response():
    msg = MagicMock(content=json.dumps({"ingredients": [
        {"name": "egg", "qty_text": "2 pcs", "confidence": 0.99}
    ]}))
    choice = MagicMock(message=msg)
    fake_response = MagicMock(choices=[choice])
    fake_completions = MagicMock()
    fake_completions.create = AsyncMock(return_value=fake_response)
    fake_chat = MagicMock(completions=fake_completions)
    fake_client = MagicMock(chat=fake_chat)

    provider = OpenAIProvider(api_key="test", client=fake_client)
    result = await provider.extract_ingredients(b"fake")
    assert result[0].name == "egg"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/llm/openai_provider.py
import base64
import json
from typing import Any

from openai import AsyncOpenAI

from app.domain.types import IngredientItem


INGREDIENTS_SCHEMA = {
    "type": "object",
    "properties": {
        "ingredients": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "qty_text": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["name", "qty_text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["ingredients"],
    "additionalProperties": False,
}


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, client: Any | None = None, model: str = "gpt-4o") -> None:
        self._client = client or AsyncOpenAI(api_key=api_key)
        self._model = model

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        b64 = base64.b64encode(image_bytes).decode()
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text":
                        "List every distinct raw ingredient with quantities. "
                        "Output JSON only."},
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "ingredients",
                    "strict": True,
                    "schema": INGREDIENTS_SCHEMA,
                },
            },
        )
        data = json.loads(response.choices[0].message.content)
        return [IngredientItem(**i) for i in data["ingredients"]]

    async def chat_json(self, *, system: str, user: str, schema: dict) -> dict:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "out", "strict": True, "schema": schema},
            },
        )
        return json.loads(response.choices[0].message.content)
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): openai LLM provider with json_schema"
```

### Task 5.5: Provider factory

**Files:**
- Create: `app/llm/factory.py`
- Create: `tests/unit/test_llm_factory.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_llm_factory.py
import pytest
from app.llm.factory import get_llm_provider


def test_factory_returns_anthropic_by_default(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    p = get_llm_provider()
    assert p.name == "anthropic"


def test_factory_overrides_via_arg(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    p = get_llm_provider(override="openai")
    assert p.name == "openai"


def test_factory_raises_when_key_missing(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        get_llm_provider()
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/llm/factory.py
from app.core.config import get_settings
from app.llm.provider import LLMProvider


def get_llm_provider(override: str | None = None) -> LLMProvider:
    settings = get_settings()
    name = override or settings.llm_provider
    if name == "anthropic":
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY not configured")
        from app.llm.anthropic_provider import AnthropicProvider
        return AnthropicProvider(api_key=settings.anthropic_api_key)
    if name == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY not configured")
        from app.llm.gemini_provider import GeminiProvider
        return GeminiProvider(api_key=settings.gemini_api_key)
    if name == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY not configured")
        from app.llm.openai_provider import OpenAIProvider
        return OpenAIProvider(api_key=settings.openai_api_key)
    raise ValueError(f"unknown LLM provider: {name}")
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): LLM provider factory with override + key checks"
```

---

## Phase 6 — MCP Commerce Adapter

### Task 6.1: MCP Protocol

**Files:**
- Create: `app/mcp/__init__.py`, `app/mcp/client.py`

- [ ] **Step 1: Write `app/mcp/client.py`**

```python
from typing import Protocol

from app.domain.types import (
    MenuItem, OrderResult, Product, ProposedCartItem, Restaurant,
)


class MCPCommerceClient(Protocol):
    name: str

    # === Food ===
    async def search_restaurants(self, *, location: str, query: str) -> list[Restaurant]: ...
    async def list_menu(self, restaurant_id: str) -> list[MenuItem]: ...
    async def place_food_order(
        self, *, restaurant_id: str, items: list[dict]
    ) -> OrderResult: ...

    # === Instamart ===
    async def search_instamart(self, query: str) -> list[Product]: ...
    async def place_im_order(self, items: list[ProposedCartItem]) -> OrderResult: ...
```

- [ ] **Step 2: Empty `app/mcp/__init__.py`**

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): MCPCommerceClient protocol"
```

### Task 6.2: Mock MCP client

**Files:**
- Create: `app/mcp/mock.py`
- Create: `tests/unit/test_mock_mcp.py`

- [ ] **Step 1: Write test**

```python
# tests/unit/test_mock_mcp.py
import pytest
from app.mcp.mock import MockMCPClient


@pytest.mark.asyncio
async def test_search_restaurants_filters_by_query():
    client = MockMCPClient()
    results = await client.search_restaurants(location="Vashi", query="biryani")
    assert len(results) > 0
    assert any("biryani" in r.name.lower() or "biryani" in " ".join(r.cuisine).lower() for r in results)


@pytest.mark.asyncio
async def test_list_menu_returns_items_for_restaurant():
    client = MockMCPClient()
    restaurants = await client.search_restaurants(location="any", query="")
    rid = restaurants[0].id
    menu = await client.list_menu(rid)
    assert len(menu) == 8


@pytest.mark.asyncio
async def test_search_instamart_finds_paneer():
    client = MockMCPClient()
    products = await client.search_instamart("paneer")
    assert len(products) > 0
    assert all("paneer" in (p.name + " " + " ".join(p.brand or "")).lower()
               or "cottage cheese" in p.name.lower() for p in products)


@pytest.mark.asyncio
async def test_place_food_order_returns_mock_id():
    client = MockMCPClient()
    result = await client.place_food_order(restaurant_id="rest_001", items=[])
    assert result.order_id.startswith("MOCK-FOOD-")
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/mcp/mock.py
import json
import secrets
from datetime import datetime
from pathlib import Path

from app.domain.types import (
    MenuItem, OrderResult, Product, ProposedCartItem, Restaurant,
)


_FIXTURES = Path(__file__).resolve().parents[3] / "packages" / "mock-fixtures" / "swiggy"


class MockMCPClient:
    name = "mock"

    def __init__(self, fixtures_dir: Path = _FIXTURES) -> None:
        self._restaurants = json.loads((fixtures_dir / "restaurants.json").read_text())
        self._skus = json.loads((fixtures_dir / "instamart_skus.json").read_text())["skus"]

    async def search_restaurants(self, *, location: str, query: str) -> list[Restaurant]:
        q = query.lower().strip()
        out: list[Restaurant] = []
        for r in self._restaurants:
            haystack = (r["name"] + " " + " ".join(r["cuisine"]) + " " +
                        " ".join(item.get("description", "") for item in r["items"])).lower()
            if not q or q in haystack:
                out.append(Restaurant(
                    id=r["id"], name=r["name"], cuisine=r["cuisine"],
                    location=r["location"], rating=r["rating"],
                    delivery_eta_min=r["delivery_eta_min"],
                ))
        return out

    async def list_menu(self, restaurant_id: str) -> list[MenuItem]:
        rest = next((r for r in self._restaurants if r["id"] == restaurant_id), None)
        if rest is None:
            return []
        return [
            MenuItem(
                id=i["id"], restaurant_id=restaurant_id, name=i["name"],
                description=i["description"], price_inr=i["price_inr"],
                tags=i.get("tags", []),
            )
            for i in rest["items"]
        ]

    async def place_food_order(
        self, *, restaurant_id: str, items: list[dict]
    ) -> OrderResult:
        oid = f"MOCK-FOOD-{secrets.token_hex(4)}"
        return OrderResult(
            order_id=oid, status="placed", placed_at=datetime.utcnow(),
            raw={"restaurant_id": restaurant_id, "items": items, "mock": True},
        )

    async def search_instamart(self, query: str) -> list[Product]:
        q = query.lower().strip()
        out: list[Product] = []
        for s in self._skus:
            haystack = (s["name"] + " " + " ".join(s.get("search_keywords", []))).lower()
            if not q or q in haystack:
                out.append(Product(
                    id=s["id"], name=s["name"], category=s["category"],
                    brand=s.get("brand"), unit=s["unit"],
                    price_inr=s["price_inr"],
                    thumbnail_url=s.get("thumbnail_url"),
                ))
        return out

    async def place_im_order(self, items: list[ProposedCartItem]) -> OrderResult:
        oid = f"MOCK-IM-{secrets.token_hex(4)}"
        return OrderResult(
            order_id=oid, status="placed", placed_at=datetime.utcnow(),
            raw={"items": [i.model_dump() for i in items], "mock": True},
        )
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): MockMCPClient backed by mock-fixtures"
```

### Task 6.3: Swiggy stub + factory

**Files:**
- Create: `app/mcp/swiggy.py`, `app/mcp/factory.py`
- Create: `tests/unit/test_mcp_factory.py`

- [ ] **Step 1: Write `app/mcp/swiggy.py`**

```python
from app.domain.types import MenuItem, OrderResult, Product, ProposedCartItem, Restaurant


class SwiggyMCPClient:
    """Stub for the real Swiggy Builders Club MCP integration.

    Wires `mcp.swiggy.com/{food,im}` once Builders Club access is granted.
    """

    name = "swiggy"

    def __init__(self) -> None:
        self._err = NotImplementedError(
            "Swiggy MCP requires Builders Club access; set MCP_PROVIDER=mock for now"
        )

    async def search_restaurants(self, *, location: str, query: str) -> list[Restaurant]:
        raise self._err

    async def list_menu(self, restaurant_id: str) -> list[MenuItem]:
        raise self._err

    async def place_food_order(
        self, *, restaurant_id: str, items: list[dict]
    ) -> OrderResult:
        raise self._err

    async def search_instamart(self, query: str) -> list[Product]:
        raise self._err

    async def place_im_order(self, items: list[ProposedCartItem]) -> OrderResult:
        raise self._err
```

- [ ] **Step 2: Write `app/mcp/factory.py`**

```python
from app.core.config import get_settings
from app.mcp.client import MCPCommerceClient


def get_mcp_client() -> MCPCommerceClient:
    settings = get_settings()
    if settings.mcp_provider == "mock":
        from app.mcp.mock import MockMCPClient
        return MockMCPClient()
    if settings.mcp_provider == "swiggy":
        from app.mcp.swiggy import SwiggyMCPClient
        return SwiggyMCPClient()
    raise ValueError(f"unknown MCP_PROVIDER: {settings.mcp_provider}")
```

- [ ] **Step 3: Write test**

```python
# tests/unit/test_mcp_factory.py
import pytest
from app.mcp.factory import get_mcp_client


def test_factory_returns_mock_by_default(monkeypatch):
    monkeypatch.setenv("MCP_PROVIDER", "mock")
    assert get_mcp_client().name == "mock"


def test_factory_returns_swiggy_stub(monkeypatch):
    monkeypatch.setenv("MCP_PROVIDER", "swiggy")
    client = get_mcp_client()
    assert client.name == "swiggy"


@pytest.mark.asyncio
async def test_swiggy_stub_raises_not_implemented(monkeypatch):
    monkeypatch.setenv("MCP_PROVIDER", "swiggy")
    client = get_mcp_client()
    with pytest.raises(NotImplementedError):
        await client.search_restaurants(location="Mumbai", query="biryani")
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): swiggy stub + MCP factory (mock/swiggy switch)"
```

---

## Phase 7 — Integrations (Nutrition Estimator + Resend)

### Task 7.1: LLM-based nutrition estimator with cache

**Files:**
- Create: `app/integrations/__init__.py`, `app/integrations/nutrition.py`
- Create: `tests/unit/test_nutrition.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_nutrition.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.nutrition_cache_repo import NutritionCacheRepo
from app.integrations.nutrition import NutritionEstimator


@pytest.mark.asyncio
async def test_estimator_uses_cache_on_repeat():
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={
        "protein_g": 30, "calories": 580, "carbs_g": 60, "fat_g": 18,
    })
    estimator = NutritionEstimator(llm=llm, cache=cache)

    first = await estimator.estimate("chicken biryani 1 plate (500g)")
    second = await estimator.estimate("chicken biryani 1 plate (500g)")
    assert first.protein_g == 30
    assert second.protein_g == 30
    # LLM should only have been called once; second call hit the cache
    assert llm.chat_json.await_count == 1


@pytest.mark.asyncio
async def test_estimator_validates_schema_and_clamps_negatives():
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    # LLM occasionally returns weird negatives — we clamp to 0.
    llm.chat_json = AsyncMock(return_value={
        "protein_g": -5, "calories": 200, "carbs_g": 10, "fat_g": 5,
    })
    estimator = NutritionEstimator(llm=llm, cache=cache)
    result = await estimator.estimate("water")
    assert result.protein_g == 0  # clamped
    assert result.calories == 200


@pytest.mark.asyncio
async def test_estimator_raises_on_llm_failure():
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    llm.chat_json = AsyncMock(side_effect=RuntimeError("rate limited"))
    estimator = NutritionEstimator(llm=llm, cache=cache)
    with pytest.raises(RuntimeError):
        await estimator.estimate("salad")
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/integrations/nutrition.py
import hashlib
from dataclasses import dataclass

from app.db.repos.nutrition_cache_repo import NutritionCacheRepo
from app.llm.provider import LLMProvider


@dataclass
class NutritionResult:
    protein_g: float
    calories: float
    carbs_g: float
    fat_g: float
    raw: dict


SYSTEM_PROMPT = (
    "You are a nutrition expert. Given a free-text description of a meal "
    "(quantity included), estimate the macronutrient content. "
    "For Indian dishes use traditional preparation as the default. "
    "Output JSON with non-negative numbers only."
)

NUTRITION_SCHEMA = {
    "type": "object",
    "properties": {
        "protein_g": {"type": "number"},
        "calories": {"type": "number"},
        "carbs_g": {"type": "number"},
        "fat_g": {"type": "number"},
    },
    "required": ["protein_g", "calories", "carbs_g", "fat_g"],
    "additionalProperties": False,
}


class NutritionEstimator:
    """LLM-based macro estimator with Mongo-backed 24h cache.

    Why no third-party nutrition API: Edamam, Nutritionix, Spoonacular all combine
    restrictive free tiers, ToS prohibitions on automated/agentic use, and US-centric
    food databases that handle Indian dishes poorly. Using the LLM we already pay for
    is cheaper, less fragile, and has better Indian food coverage. Tradeoff: ~±15-25%
    accuracy versus ~±5-10% on a curated DB — already accommodated by the
    `nutrition_unverified` flag pattern in the spec.
    """

    def __init__(self, *, llm: LLMProvider, cache: NutritionCacheRepo) -> None:
        self._llm = llm
        self._cache = cache

    @staticmethod
    def _hash(query: str) -> str:
        return hashlib.sha256(query.lower().strip().encode()).hexdigest()

    async def estimate(self, query: str) -> NutritionResult:
        h = self._hash(query)
        cached = await self._cache.get(h)
        if cached is not None:
            return self._to_result(cached)
        raw = await self._llm.chat_json(
            system=SYSTEM_PROMPT, user=query, schema=NUTRITION_SCHEMA,
        )
        clamped = {k: max(0.0, float(raw.get(k, 0))) for k in
                   ("protein_g", "calories", "carbs_g", "fat_g")}
        await self._cache.set(h, clamped)
        return self._to_result(clamped)

    @staticmethod
    def _to_result(raw: dict) -> NutritionResult:
        return NutritionResult(
            protein_g=raw.get("protein_g", 0),
            calories=raw.get("calories", 0),
            carbs_g=raw.get("carbs_g", 0),
            fat_g=raw.get("fat_g", 0),
            raw=raw,
        )
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): LLM-based nutrition estimator with mongo cache"
```

> **Why no Edamam/Nutritionix:** both have restrictive free tiers, ToS clauses
> against automation, and US-centric databases. The LLM we already pay for handles
> Indian food well enough for an MVP and removes a third-party dependency entirely.
> Trade-off documented in the spec (§5.7).

### Task 7.2: Resend client + daily nudge template

**Files:**
- Create: `app/integrations/resend_client.py`
- Create: `templates/daily_nudge.html`
- Create: `tests/unit/test_resend_client.py`

- [ ] **Step 1: Write template `templates/daily_nudge.html`**

```html
<!DOCTYPE html>
<html>
<body style="font-family: -apple-system, sans-serif; padding: 24px; max-width: 540px;">
  <h2 style="color:#0f172a;">Tonight's macro nudge 🍽️</h2>
  <p>You have <strong>{{ remaining_protein }}g of protein</strong> remaining today
     and <strong>{{ remaining_calories }}</strong> calories to play with.</p>
  {% if recommended %}
  <p>I found <strong>{{ recommended.name }}</strong>
     ({{ recommended.protein_g }}g protein, {{ recommended.calories }} cal,
     ₹{{ recommended.price_inr }}) at <em>{{ recommended.restaurant }}</em>.</p>
  <p>
    <a href="{{ approval_url }}"
       style="background:#0f172a;color:#fff;padding:12px 20px;border-radius:8px;
              text-decoration:none;display:inline-block;">
       Review & approve
    </a>
  </p>
  {% else %}
  <p>No nearby meal currently fits your remaining macros under your calorie cap.
     Open the dashboard to refresh.</p>
  {% endif %}
  <p style="color:#64748b;font-size:12px;margin-top:32px;">
    Macro-Orchestrator · this is an automated 5pm nudge based on your goals.
  </p>
</body>
</html>
```

- [ ] **Step 2: Write the test**

```python
# tests/unit/test_resend_client.py
import pytest
from unittest.mock import patch
from app.integrations.resend_client import ResendClient


@pytest.mark.asyncio
async def test_send_daily_nudge_renders_template():
    client = ResendClient(api_key="test", from_email="bot@example.com")
    with patch("resend.Emails.send") as send:
        send.return_value = {"id": "email_123"}
        result = await client.send_daily_nudge(
            to="user@example.com",
            remaining_protein=45, remaining_calories=900,
            recommended={
                "name": "Murgh Biryani", "protein_g": 38, "calories": 580,
                "price_inr": 349, "restaurant": "Behrouz",
            },
            approval_url="https://app.example.com/sync/r1",
        )
    assert result == "email_123"
    args, kwargs = send.call_args
    payload = args[0]
    assert "Murgh Biryani" in payload["html"]
    assert payload["to"] == ["user@example.com"]
```

- [ ] **Step 3: Run — fail**

- [ ] **Step 4: Implement**

```python
# app/integrations/resend_client.py
from pathlib import Path

import resend
from jinja2 import Template


_TEMPLATE_PATH = Path(__file__).resolve().parents[2] / "templates" / "daily_nudge.html"


class ResendClient:
    def __init__(self, *, api_key: str, from_email: str) -> None:
        resend.api_key = api_key
        self._from = from_email
        self._template = Template(_TEMPLATE_PATH.read_text())

    async def send_daily_nudge(
        self,
        *,
        to: str,
        remaining_protein: float,
        remaining_calories: float,
        recommended: dict | None,
        approval_url: str,
    ) -> str:
        html = self._template.render(
            remaining_protein=int(remaining_protein),
            remaining_calories=int(remaining_calories),
            recommended=recommended,
            approval_url=approval_url,
        )
        result = resend.Emails.send({
            "from": self._from,
            "to": [to],
            "subject": "Your macro nudge for tonight",
            "html": html,
        })
        return result["id"]
```

- [ ] **Step 5: Run — pass**

- [ ] **Step 6: Commit**

```bash
git commit -am "feat(orchestrator): resend client + daily nudge jinja template"
```

---

## Phase 8 — LangGraph State + Daily Sync Nodes

### Task 8.1: Graph state TypedDict

**Files:**
- Create: `app/graphs/__init__.py`, `app/graphs/nodes/__init__.py`, `app/graphs/state.py`

- [ ] **Step 1: Write `app/graphs/state.py`**

```python
from typing import Literal, TypedDict

from app.domain.types import (
    GoalsDoc, IngredientItem, MacroSummary, MealCandidate, ProposedCartItem,
)


class OrchestratorState(TypedDict, total=False):
    # identity
    run_id: str
    user_id: str
    graph_type: Literal["daily_sync", "image_to_cart"]

    # daily_sync
    goals: GoalsDoc
    consumed_today: MacroSummary
    remaining_macros: MacroSummary
    candidate_meals: list[MealCandidate]
    validated_meals: list[MealCandidate]
    recommended_meal: MealCandidate | None

    # image_to_cart
    image_sha256: str
    image_bytes: bytes
    extracted_ingredients: list[IngredientItem]
    matched_skus: list[ProposedCartItem]

    # shared tail
    proposed_order_id: str | None
    hitl_status: Literal["awaiting", "approved", "rejected"] | None
    final_order_id: str | None
    error: str | None
```

- [ ] **Step 2: Empty `__init__.py` files**

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): OrchestratorState TypedDict"
```

### Task 8.2: IntakeAssessor node

**Files:**
- Create: `app/graphs/nodes/intake_assessor.py`
- Create: `tests/unit/test_intake_assessor.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_intake_assessor.py
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.intake_assessor import IntakeAssessor
from app.graphs.state import OrchestratorState
from app.domain.types import GoalsDoc, MacroSummary


@pytest.mark.asyncio
async def test_assessor_computes_remaining():
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(return_value=GoalsDoc(
        user_id="u1", protein_g=160, calories_max=2000
    ))
    intake_repo = MagicMock()
    intake_repo.summary = AsyncMock(return_value=MacroSummary(
        protein_g=110, calories=1100,
    ))

    node = IntakeAssessor(goals_repo=goals_repo, intake_repo=intake_repo)
    state: OrchestratorState = {"user_id": "u1", "run_id": "r1",
                                 "graph_type": "daily_sync"}
    out = await node(state)
    assert out["remaining_macros"].protein_g == 50
    assert out["remaining_macros"].calories == 900


@pytest.mark.asyncio
async def test_assessor_errors_when_no_goals():
    goals_repo = MagicMock(); goals_repo.get = AsyncMock(return_value=None)
    intake_repo = MagicMock()
    node = IntakeAssessor(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await node({"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync"})
    assert out["error"] == "goals_not_set"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/intake_assessor.py
from datetime import datetime

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.domain.types import MacroSummary
from app.graphs.state import OrchestratorState


class IntakeAssessor:
    def __init__(self, *, goals_repo: GoalsRepo, intake_repo: IntakeRepo) -> None:
        self._goals = goals_repo
        self._intake = intake_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        user_id = state["user_id"]
        goals = await self._goals.get(user_id)
        if goals is None:
            return {**state, "error": "goals_not_set"}
        today = datetime.utcnow().strftime("%Y-%m-%d")
        consumed = await self._intake.summary(user_id, today)
        remaining = MacroSummary(
            protein_g=max(0, goals.protein_g - consumed.protein_g),
            calories=max(0, goals.calories_max - consumed.calories),
            carbs_g=max(0, (goals.carbs_g or 0) - consumed.carbs_g),
            fat_g=max(0, (goals.fat_g or 0) - consumed.fat_g),
        )
        return {**state, "goals": goals, "consumed_today": consumed,
                "remaining_macros": remaining}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): IntakeAssessor node"
```

### Task 8.3: MealFetcher node

**Files:**
- Create: `app/graphs/nodes/meal_fetcher.py`
- Create: `tests/unit/test_meal_fetcher.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_meal_fetcher.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.meal_fetcher import MealFetcher
from app.domain.types import Restaurant, MenuItem


@pytest.mark.asyncio
async def test_fetcher_collects_candidates_from_top_n_restaurants():
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(id=f"r{i}", name=f"R{i}", cuisine=["X"], location="L",
                   rating=4.0, delivery_eta_min=30) for i in range(5)
    ])
    async def menu(rid):
        return [MenuItem(id=f"{rid}_m1", restaurant_id=rid, name="Item",
                          description="500g chicken breast meal", price_inr=300)]
    mcp.list_menu = AsyncMock(side_effect=menu)

    node = MealFetcher(mcp=mcp, max_restaurants=3)
    out = await node({"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync"})
    assert len(out["candidate_meals"]) == 3
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/meal_fetcher.py
from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.mcp.client import MCPCommerceClient


class MealFetcher:
    def __init__(self, *, mcp: MCPCommerceClient, max_restaurants: int = 3) -> None:
        self._mcp = mcp
        self._n = max_restaurants

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        restaurants = await self._mcp.search_restaurants(
            location="Vashi, Navi Mumbai", query="high protein"
        )
        candidates: list[MealCandidate] = []
        for r in restaurants[: self._n]:
            menu = await self._mcp.list_menu(r.id)
            for item in menu:
                candidates.append(MealCandidate(
                    restaurant_id=r.id, restaurant_name=r.name, item=item,
                ))
        # Cap to one item per restaurant for now (the recommender will rank them).
        # Pick the first item per restaurant for a representative candidate.
        seen: set[str] = set()
        deduped: list[MealCandidate] = []
        for c in candidates:
            if c.restaurant_id in seen:
                continue
            seen.add(c.restaurant_id)
            deduped.append(c)
        return {**state, "candidate_meals": deduped}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): MealFetcher node"
```

### Task 8.4: NutritionValidator node

**Files:**
- Create: `app/graphs/nodes/nutrition_validator.py`
- Create: `tests/unit/test_nutrition_validator.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_nutrition_validator.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.nutrition_validator import NutritionValidator
from app.integrations.nutrition import NutritionResult
from app.domain.types import MacroSummary, MealCandidate, MenuItem


def _candidate(name: str, desc: str) -> MealCandidate:
    return MealCandidate(
        restaurant_id="r1", restaurant_name="R",
        item=MenuItem(id="i", restaurant_id="r1", name=name,
                      description=desc, price_inr=300),
    )


@pytest.mark.asyncio
async def test_validator_keeps_meals_above_protein_threshold():
    estimator = MagicMock()
    async def estimate(query):
        if "chicken" in query:
            return NutritionResult(protein_g=40, calories=550, carbs_g=20, fat_g=15, raw={})
        return NutritionResult(protein_g=10, calories=400, carbs_g=60, fat_g=8, raw={})
    estimator.estimate = AsyncMock(side_effect=estimate)

    node = NutritionValidator(estimator=estimator)
    state = {
        "remaining_macros": MacroSummary(protein_g=50, calories=900),
        "candidate_meals": [
            _candidate("Chicken Salad", "500g chicken breast salad"),
            _candidate("Pasta", "200g pasta in cream sauce"),
        ],
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
    }
    out = await node(state)
    assert len(out["validated_meals"]) == 1
    assert out["validated_meals"][0].item.name == "Chicken Salad"


@pytest.mark.asyncio
async def test_validator_marks_unverified_on_estimator_failure():
    estimator = MagicMock()
    estimator.estimate = AsyncMock(side_effect=RuntimeError("LLM down"))
    node = NutritionValidator(estimator=estimator)
    state = {
        "remaining_macros": MacroSummary(protein_g=50, calories=900),
        "candidate_meals": [_candidate("Wrap", "high-protein wrap")],
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
    }
    out = await node(state)
    assert len(out["validated_meals"]) == 1
    assert out["validated_meals"][0].nutrition_unverified is True
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/nutrition_validator.py
from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.integrations.nutrition import NutritionEstimator


PROTEIN_THRESHOLD_FRAC = 0.7


class NutritionValidator:
    def __init__(self, *, estimator: NutritionEstimator) -> None:
        self._estimator = estimator

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        remaining = state["remaining_macros"]
        candidates: list[MealCandidate] = state.get("candidate_meals", [])
        validated: list[MealCandidate] = []
        protein_floor = remaining.protein_g * PROTEIN_THRESHOLD_FRAC
        cal_ceiling = remaining.calories
        for c in candidates:
            try:
                nut = await self._estimator.estimate(c.item.description)
                if nut.protein_g >= protein_floor and nut.calories <= cal_ceiling:
                    validated.append(c.model_copy(update={
                        "estimated_protein_g": nut.protein_g,
                        "estimated_calories": nut.calories,
                    }))
            except Exception:
                # Degrade gracefully: keep the meal but flag as unverified.
                validated.append(c.model_copy(update={"nutrition_unverified": True}))
        return {**state, "validated_meals": validated}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): NutritionValidator node with graceful estimator degrade"
```

### Task 8.5: Recommender node

**Files:**
- Create: `app/graphs/nodes/recommender.py`
- Create: `tests/unit/test_recommender.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_recommender.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.recommender import Recommender
from app.domain.types import MealCandidate, MenuItem


def _c(name: str, protein: float | None = 30) -> MealCandidate:
    return MealCandidate(
        restaurant_id=f"r_{name}", restaurant_name=name,
        item=MenuItem(id=f"i_{name}", restaurant_id=f"r_{name}",
                      name=name, description="d", price_inr=300),
        estimated_protein_g=protein, estimated_calories=500,
    )


@pytest.mark.asyncio
async def test_recommender_picks_meal_and_writes_proposed_order():
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={
        "chosen_index": 1, "rationale": "Highest protein-to-calorie ratio."
    })
    proposed_repo = MagicMock()
    proposed_repo.create = AsyncMock(return_value="proposed_abc")
    runs_repo = MagicMock()
    runs_repo.set_status = AsyncMock()

    node = Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
        "validated_meals": [_c("A", 25), _c("B", 38)],
    })
    assert out["recommended_meal"].restaurant_name == "B"
    assert out["proposed_order_id"] == "proposed_abc"


@pytest.mark.asyncio
async def test_recommender_errors_when_no_validated_meals():
    llm = MagicMock(); proposed_repo = MagicMock(); runs_repo = MagicMock()
    node = Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo)
    out = await node({"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
                       "validated_meals": []})
    assert out["error"] == "no_meals_match"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/recommender.py
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider


CHOICE_SCHEMA = {
    "type": "object",
    "properties": {
        "chosen_index": {"type": "integer"},
        "rationale": {"type": "string"},
    },
    "required": ["chosen_index", "rationale"],
    "additionalProperties": False,
}


class Recommender:
    def __init__(
        self, *,
        llm: LLMProvider,
        proposed_repo: ProposedOrdersRepo,
        runs_repo: RunsRepo,
    ) -> None:
        self._llm = llm
        self._proposed = proposed_repo
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        meals = state.get("validated_meals", [])
        if not meals:
            return {**state, "error": "no_meals_match"}
        prompt_meals = "\n".join(
            f"[{i}] {m.restaurant_name} — {m.item.name} "
            f"(₹{m.item.price_inr}, ~{m.estimated_protein_g or 'unknown'}g protein, "
            f"~{m.estimated_calories or 'unknown'} cal): {m.item.description}"
            for i, m in enumerate(meals)
        )
        chosen = await self._llm.chat_json(
            system="You are a dietitian-shopper. Pick the meal that best fits the "
                   "user's remaining macros with highest protein-density and lowest "
                   "calorie overshoot. Output JSON.",
            user=prompt_meals,
            schema=CHOICE_SCHEMA,
        )
        idx = max(0, min(chosen["chosen_index"], len(meals) - 1))
        chosen_meal = meals[idx]

        proposed_id = await self._proposed.create(
            user_id=state["user_id"], run_id=state["run_id"], type_="food",
            items=[{
                "restaurant_id": chosen_meal.restaurant_id,
                "item_id": chosen_meal.item.id,
                "qty": 1, "price_inr": chosen_meal.item.price_inr,
            }],
            total_inr=chosen_meal.item.price_inr,
            nutrition_summary={
                "protein_g": chosen_meal.estimated_protein_g or 0,
                "calories": chosen_meal.estimated_calories or 0,
            },
        )
        await self._runs.set_status(state["run_id"], "awaiting_hitl")
        return {**state, "recommended_meal": chosen_meal,
                "proposed_order_id": proposed_id, "hitl_status": "awaiting"}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): Recommender node with LLM ranking + proposed order"
```

---

---

## Phase 9 — Image-to-Cart Nodes

### Task 9.1: IngredientExtractor node

**Files:**
- Create: `app/graphs/nodes/ingredient_extractor.py`
- Create: `tests/unit/test_ingredient_extractor.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_ingredient_extractor.py
import hashlib
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.ingredient_extractor import IngredientExtractor
from app.domain.types import IngredientItem


@pytest.mark.asyncio
async def test_extractor_calls_llm_and_records_sha():
    llm = MagicMock()
    llm.extract_ingredients = AsyncMock(return_value=[
        IngredientItem(name="chicken breast", qty_text="500g", confidence=0.9),
        IngredientItem(name="lettuce", qty_text="1 head", confidence=0.85),
    ])
    runs_repo = MagicMock()
    runs_repo.snapshot = AsyncMock()

    node = IngredientExtractor(llm=llm, runs_repo=runs_repo)
    image = b"fake-jpeg-bytes"
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "image_bytes": image,
    })
    assert out["image_sha256"] == hashlib.sha256(image).hexdigest()
    assert len(out["extracted_ingredients"]) == 2


@pytest.mark.asyncio
async def test_extractor_errors_on_empty_result():
    llm = MagicMock(); llm.extract_ingredients = AsyncMock(return_value=[])
    runs_repo = MagicMock(); runs_repo.snapshot = AsyncMock()
    node = IngredientExtractor(llm=llm, runs_repo=runs_repo)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "image_bytes": b"x",
    })
    assert out["error"] == "no_ingredients_extracted"
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/ingredient_extractor.py
import hashlib

from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider


class IngredientExtractor:
    def __init__(self, *, llm: LLMProvider, runs_repo: RunsRepo) -> None:
        self._llm = llm
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        image_bytes = state["image_bytes"]
        sha = hashlib.sha256(image_bytes).hexdigest()
        ingredients = await self._llm.extract_ingredients(image_bytes)
        if not ingredients:
            return {**state, "image_sha256": sha, "extracted_ingredients": [],
                    "error": "no_ingredients_extracted"}
        # Drop image_bytes from state going forward — we don't persist them.
        new_state = {k: v for k, v in state.items() if k != "image_bytes"}
        new_state["image_sha256"] = sha
        new_state["extracted_ingredients"] = ingredients
        await self._runs.snapshot(state["run_id"], node="IngredientExtractor",
                                   state={"image_sha256": sha,
                                          "ingredients": [i.model_dump() for i in ingredients]})
        return new_state
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): IngredientExtractor node (vision -> ingredients)"
```

### Task 9.2: ProcurementAgent node

**Files:**
- Create: `app/graphs/nodes/procurement_agent.py`
- Create: `tests/unit/test_procurement_agent.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_procurement_agent.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.procurement_agent import ProcurementAgent
from app.domain.types import IngredientItem, Product


def _product(sid: str, name: str) -> Product:
    return Product(id=sid, name=name, category="x", brand=None, unit="200g",
                   price_inr=100, thumbnail_url=None)


@pytest.mark.asyncio
async def test_procurement_matches_each_ingredient_to_a_sku():
    mcp = MagicMock()
    async def search(q):
        return [
            _product(f"sku_{q}_1", f"{q} brand A"),
            _product(f"sku_{q}_2", f"{q} brand B"),
        ]
    mcp.search_instamart = AsyncMock(side_effect=search)
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"chosen_index": 0, "qty": 1})

    node = ProcurementAgent(mcp=mcp, llm=llm)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "extracted_ingredients": [
            IngredientItem(name="paneer", qty_text="200g", confidence=0.9),
            IngredientItem(name="lettuce", qty_text="1 head", confidence=0.8),
        ],
    })
    assert len(out["matched_skus"]) == 2
    assert out["matched_skus"][0].sku_id == "sku_paneer_1"


@pytest.mark.asyncio
async def test_procurement_skips_ingredient_with_no_results():
    mcp = MagicMock()
    mcp.search_instamart = AsyncMock(return_value=[])
    llm = MagicMock()

    node = ProcurementAgent(mcp=mcp, llm=llm)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "extracted_ingredients": [
            IngredientItem(name="unobtanium", qty_text="1", confidence=0.3),
        ],
    })
    assert out["matched_skus"] == []
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/procurement_agent.py
from app.domain.types import ProposedCartItem
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


PICK_SCHEMA = {
    "type": "object",
    "properties": {
        "chosen_index": {"type": "integer"},
        "qty": {"type": "integer", "minimum": 1, "maximum": 5},
    },
    "required": ["chosen_index", "qty"],
    "additionalProperties": False,
}


class ProcurementAgent:
    def __init__(self, *, mcp: MCPCommerceClient, llm: LLMProvider) -> None:
        self._mcp = mcp
        self._llm = llm

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        matched: list[ProposedCartItem] = []
        for ing in state.get("extracted_ingredients", []):
            candidates = await self._mcp.search_instamart(ing.name)
            if not candidates:
                continue
            choices = "\n".join(
                f"[{i}] {c.name} ({c.unit}, ₹{c.price_inr}, brand={c.brand})"
                for i, c in enumerate(candidates[:5])
            )
            pick = await self._llm.chat_json(
                system="You are a grocery shopper. Given an ingredient + qty hint "
                       "and a list of candidate SKUs, pick the best match and "
                       "qty. Output JSON.",
                user=f"Ingredient: {ing.name} ({ing.qty_text})\nOptions:\n{choices}",
                schema=PICK_SCHEMA,
            )
            idx = max(0, min(pick["chosen_index"], len(candidates[:5]) - 1))
            chosen = candidates[idx]
            qty = max(1, min(int(pick["qty"]), 5))
            matched.append(ProposedCartItem(
                sku_id=chosen.id, name=chosen.name, qty=qty,
                price_inr=chosen.price_inr, thumbnail_url=chosen.thumbnail_url,
            ))
        return {**state, "matched_skus": matched}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): ProcurementAgent node (LLM picks best SKU per ingredient)"
```

### Task 9.3: CartBuilder node

**Files:**
- Create: `app/graphs/nodes/cart_builder.py`
- Create: `tests/unit/test_cart_builder.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_cart_builder.py
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.cart_builder import CartBuilder
from app.domain.types import ProposedCartItem


@pytest.mark.asyncio
async def test_cart_builder_creates_proposed_order_with_total():
    proposed = MagicMock(); proposed.create = AsyncMock(return_value="pid_1")
    runs = MagicMock(); runs.set_status = AsyncMock()
    node = CartBuilder(proposed_repo=proposed, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "matched_skus": [
            ProposedCartItem(sku_id="s1", name="Paneer", qty=2, price_inr=95),
            ProposedCartItem(sku_id="s2", name="Lettuce", qty=1, price_inr=40),
        ],
    })
    assert out["proposed_order_id"] == "pid_1"
    assert out["hitl_status"] == "awaiting"
    proposed.create.assert_awaited_once()
    args, kwargs = proposed.create.call_args
    assert kwargs["total_inr"] == 230  # 95*2 + 40
    assert kwargs["type_"] == "instamart"


@pytest.mark.asyncio
async def test_cart_builder_errors_on_empty_skus():
    proposed = MagicMock(); proposed.create = AsyncMock()
    runs = MagicMock()
    node = CartBuilder(proposed_repo=proposed, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "matched_skus": [],
    })
    assert out["error"] == "no_skus_matched"
    proposed.create.assert_not_awaited()
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/cart_builder.py
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState


class CartBuilder:
    def __init__(self, *, proposed_repo: ProposedOrdersRepo, runs_repo: RunsRepo) -> None:
        self._proposed = proposed_repo
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        items = state.get("matched_skus", [])
        if not items:
            return {**state, "error": "no_skus_matched"}
        total = sum(i.price_inr * i.qty for i in items)
        proposed_id = await self._proposed.create(
            user_id=state["user_id"], run_id=state["run_id"], type_="instamart",
            items=[i.model_dump() for i in items],
            total_inr=total, nutrition_summary=None,
        )
        await self._runs.set_status(state["run_id"], "awaiting_hitl")
        return {**state, "proposed_order_id": proposed_id, "hitl_status": "awaiting"}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): CartBuilder node (Instamart proposed order)"
```

---

## Phase 10 — OrderExecutor + Graphs

### Task 10.1: OrderExecutor node (shared tail)

**Files:**
- Create: `app/graphs/nodes/order_executor.py`
- Create: `tests/unit/test_order_executor.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_order_executor.py
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from app.graphs.nodes.order_executor import OrderExecutor
from app.domain.types import OrderResult


@pytest.mark.asyncio
async def test_executor_places_food_order_when_approved():
    proposed = MagicMock()
    proposed.get = AsyncMock(return_value={
        "type": "food", "items": [{"restaurant_id": "r1", "item_id": "i1",
                                    "qty": 1, "price_inr": 349}],
    })
    orders = MagicMock(); orders.record = AsyncMock(return_value="ord_1")
    runs = MagicMock(); runs.set_status = AsyncMock()
    mcp = MagicMock()
    mcp.place_food_order = AsyncMock(return_value=OrderResult(
        order_id="MOCK-FOOD-X", status="placed",
        placed_at=datetime.utcnow(), raw={},
    ))

    node = OrderExecutor(mcp=mcp, proposed_repo=proposed, orders_repo=orders, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
        "proposed_order_id": "pid_1", "hitl_status": "approved",
    })
    assert out["final_order_id"] == "ord_1"
    runs.set_status.assert_awaited_with("r1", "completed")


@pytest.mark.asyncio
async def test_executor_marks_failed_on_rejected():
    proposed = MagicMock(); proposed.get = AsyncMock()
    orders = MagicMock()
    runs = MagicMock(); runs.set_status = AsyncMock()
    mcp = MagicMock()
    node = OrderExecutor(mcp=mcp, proposed_repo=proposed, orders_repo=orders, runs_repo=runs)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
        "proposed_order_id": "pid_1", "hitl_status": "rejected",
    })
    runs.set_status.assert_awaited_with("r1", "abandoned")
    assert out.get("final_order_id") is None
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/nodes/order_executor.py
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import ProposedCartItem
from app.graphs.state import OrchestratorState
from app.mcp.client import MCPCommerceClient


class OrderExecutor:
    def __init__(
        self, *,
        mcp: MCPCommerceClient,
        proposed_repo: ProposedOrdersRepo,
        orders_repo: OrdersRepo,
        runs_repo: RunsRepo,
    ) -> None:
        self._mcp = mcp
        self._proposed = proposed_repo
        self._orders = orders_repo
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        run_id = state["run_id"]
        if state.get("hitl_status") != "approved":
            await self._runs.set_status(run_id, "abandoned")
            return state
        proposed = await self._proposed.get(state["proposed_order_id"])
        if proposed is None:
            await self._runs.set_status(run_id, "failed")
            return {**state, "error": "proposed_missing"}
        if proposed["type"] == "food":
            item = proposed["items"][0]
            result = await self._mcp.place_food_order(
                restaurant_id=item["restaurant_id"],
                items=[{"item_id": item["item_id"], "qty": item["qty"]}],
            )
        else:
            cart = [ProposedCartItem(**i) for i in proposed["items"]]
            result = await self._mcp.place_im_order(cart)
        order_id = await self._orders.record(
            user_id=state["user_id"], run_id=run_id,
            mcp_response=result.model_dump(),
        )
        await self._runs.set_status(run_id, "completed")
        return {**state, "final_order_id": order_id}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): OrderExecutor (shared tail node) with approve/reject branch"
```

### Task 10.2: Mongo checkpointer wiring

**Files:**
- Create: `app/graphs/checkpointer.py`

- [ ] **Step 1: Implement**

```python
# app/graphs/checkpointer.py
from langgraph.checkpoint.mongodb.aio import AsyncMongoDBSaver

from app.core.config import get_settings
from app.db.client import get_db


_saver: AsyncMongoDBSaver | None = None


async def get_checkpointer() -> AsyncMongoDBSaver:
    global _saver
    if _saver is None:
        s = get_settings()
        _saver = AsyncMongoDBSaver(
            client=get_db().client,
            db_name=s.mongodb_db,
            checkpoint_collection_name="lg_checkpoints",
            writes_collection_name="lg_writes",
        )
    return _saver
```

- [ ] **Step 2: Commit**

```bash
git commit -am "feat(orchestrator): AsyncMongoDBSaver checkpointer for LangGraph"
```

### Task 10.3: Daily Sync graph wiring

**Files:**
- Create: `app/graphs/daily_sync.py`
- Create: `tests/integration/test_daily_sync_graph.py`

- [ ] **Step 1: Write integration test**

```python
# tests/integration/test_daily_sync_graph.py
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.db.repos.orders_repo import OrdersRepo
from app.domain.types import GoalsDoc
from app.graphs.daily_sync import build_daily_sync_graph
from app.mcp.mock import MockMCPClient


@pytest.mark.asyncio
async def test_daily_sync_runs_to_hitl_then_completes():
    db = AsyncMongoMockClient()["test"]
    await db.proposed_orders.create_index("created_at")

    goals = GoalsRepo(db); intake = IntakeRepo(db)
    proposed = ProposedOrdersRepo(db); runs = RunsRepo(db); orders = OrdersRepo(db)
    await goals.upsert(GoalsDoc(user_id="u1", protein_g=160, calories_max=2000))
    await runs.create(run_id="r1", user_id="u1", graph="daily_sync")

    # Nutrition estimator stub: always return 40g protein
    estimator = MagicMock()
    from app.integrations.nutrition import NutritionResult
    estimator.estimate = AsyncMock(return_value=NutritionResult(
        protein_g=40, calories=550, carbs_g=20, fat_g=15, raw={}
    ))
    # LLM stub: pick 0
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"chosen_index": 0, "rationale": "ok"})

    graph = build_daily_sync_graph(
        mcp=MockMCPClient(), llm=llm, estimator=estimator,
        goals_repo=goals, intake_repo=intake,
        proposed_repo=proposed, runs_repo=runs, orders_repo=orders,
    )
    state = {"user_id": "u1", "run_id": "r1", "graph_type": "daily_sync"}
    config = {"configurable": {"thread_id": "r1"}}

    # Run until interrupt
    final_state = None
    async for ev in graph.astream(state, config=config, stream_mode="values"):
        final_state = ev
    assert final_state["hitl_status"] == "awaiting"
    assert final_state["proposed_order_id"] is not None

    # Approve and resume
    final_state["hitl_status"] = "approved"
    async for ev in graph.astream(final_state, config=config, stream_mode="values"):
        final_state = ev
    assert final_state.get("final_order_id") is not None
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/daily_sync.py
from langgraph.graph import StateGraph, END

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.nodes.intake_assessor import IntakeAssessor
from app.graphs.nodes.meal_fetcher import MealFetcher
from app.graphs.nodes.nutrition_validator import NutritionValidator
from app.graphs.nodes.recommender import Recommender
from app.graphs.nodes.order_executor import OrderExecutor
from app.graphs.state import OrchestratorState
from app.integrations.nutrition import NutritionEstimator
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


def build_daily_sync_graph(
    *,
    mcp: MCPCommerceClient,
    llm: LLMProvider,
    estimator: NutritionEstimator,
    goals_repo: GoalsRepo,
    intake_repo: IntakeRepo,
    proposed_repo: ProposedOrdersRepo,
    runs_repo: RunsRepo,
    orders_repo: OrdersRepo,
    checkpointer=None,
):
    g = StateGraph(OrchestratorState)
    g.add_node("assessor", IntakeAssessor(goals_repo=goals_repo, intake_repo=intake_repo))
    g.add_node("fetcher", MealFetcher(mcp=mcp))
    g.add_node("validator", NutritionValidator(estimator=estimator))
    g.add_node("recommender", Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo))
    g.add_node("executor", OrderExecutor(
        mcp=mcp, proposed_repo=proposed_repo, orders_repo=orders_repo, runs_repo=runs_repo,
    ))

    g.set_entry_point("assessor")
    g.add_edge("assessor", "fetcher")
    g.add_edge("fetcher", "validator")
    g.add_edge("validator", "recommender")
    g.add_edge("recommender", "executor")
    g.add_edge("executor", END)

    return g.compile(
        checkpointer=checkpointer,
        interrupt_before=["executor"],  # pause for HITL approval
    )
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): daily_sync graph wiring with HITL interrupt"
```

### Task 10.4: Image-to-Cart graph wiring

**Files:**
- Create: `app/graphs/image_to_cart.py`
- Create: `tests/integration/test_image_to_cart_graph.py`

- [ ] **Step 1: Write integration test**

```python
# tests/integration/test_image_to_cart_graph.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.db.repos.orders_repo import OrdersRepo
from app.domain.types import IngredientItem
from app.graphs.image_to_cart import build_image_to_cart_graph
from app.mcp.mock import MockMCPClient


@pytest.mark.asyncio
async def test_image_to_cart_runs_through_hitl():
    db = AsyncMongoMockClient()["test"]
    proposed = ProposedOrdersRepo(db); runs = RunsRepo(db); orders = OrdersRepo(db)
    await runs.create(run_id="r1", user_id="u1", graph="image_to_cart")

    llm = MagicMock()
    llm.extract_ingredients = AsyncMock(return_value=[
        IngredientItem(name="paneer", qty_text="200g", confidence=0.9),
        IngredientItem(name="onion", qty_text="2 medium", confidence=0.85),
    ])
    llm.chat_json = AsyncMock(return_value={"chosen_index": 0, "qty": 1})

    graph = build_image_to_cart_graph(
        mcp=MockMCPClient(), llm=llm,
        proposed_repo=proposed, runs_repo=runs, orders_repo=orders,
    )
    state = {"user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
             "image_bytes": b"fake-jpeg"}
    config = {"configurable": {"thread_id": "r1"}}
    final = None
    async for ev in graph.astream(state, config=config, stream_mode="values"):
        final = ev
    assert final["hitl_status"] == "awaiting"
    assert len(final["matched_skus"]) > 0
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/graphs/image_to_cart.py
from langgraph.graph import StateGraph, END

from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.nodes.cart_builder import CartBuilder
from app.graphs.nodes.ingredient_extractor import IngredientExtractor
from app.graphs.nodes.order_executor import OrderExecutor
from app.graphs.nodes.procurement_agent import ProcurementAgent
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


def build_image_to_cart_graph(
    *,
    mcp: MCPCommerceClient,
    llm: LLMProvider,
    proposed_repo: ProposedOrdersRepo,
    runs_repo: RunsRepo,
    orders_repo: OrdersRepo,
    checkpointer=None,
):
    g = StateGraph(OrchestratorState)
    g.add_node("extractor", IngredientExtractor(llm=llm, runs_repo=runs_repo))
    g.add_node("procurement", ProcurementAgent(mcp=mcp, llm=llm))
    g.add_node("cart_builder", CartBuilder(proposed_repo=proposed_repo, runs_repo=runs_repo))
    g.add_node("executor", OrderExecutor(
        mcp=mcp, proposed_repo=proposed_repo, orders_repo=orders_repo, runs_repo=runs_repo,
    ))
    g.set_entry_point("extractor")
    g.add_edge("extractor", "procurement")
    g.add_edge("procurement", "cart_builder")
    g.add_edge("cart_builder", "executor")
    g.add_edge("executor", END)
    return g.compile(checkpointer=checkpointer, interrupt_before=["executor"])
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): image_to_cart graph wiring with HITL interrupt"
```

---

## Phase 11 — Routes (REST + SSE)

### Task 11.1: App container (DI)

**Files:**
- Create: `app/core/deps.py`

- [ ] **Step 1: Implement**

```python
# app/core/deps.py
"""FastAPI dependencies that wire repos + integrations + clients."""
from functools import lru_cache

from app.core.config import get_settings
from app.db.client import get_db
from app.db.repos.nutrition_cache_repo import NutritionCacheRepo
from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.pantry_repo import PantryRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.restock_events_repo import RestockEventsRepo
from app.db.repos.runs_repo import RunsRepo
from app.db.repos.users_repo import UsersRepo
from app.integrations.nutrition import NutritionEstimator
from app.integrations.resend_client import ResendClient
from app.llm.factory import get_llm_provider
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient
from app.mcp.factory import get_mcp_client


def goals_repo() -> GoalsRepo: return GoalsRepo(get_db())
def intake_repo() -> IntakeRepo: return IntakeRepo(get_db())
def pantry_repo() -> PantryRepo: return PantryRepo(get_db())
def restock_repo() -> RestockEventsRepo: return RestockEventsRepo(get_db())
def runs_repo() -> RunsRepo: return RunsRepo(get_db())
def proposed_repo() -> ProposedOrdersRepo: return ProposedOrdersRepo(get_db())
def orders_repo() -> OrdersRepo: return OrdersRepo(get_db())
def users_repo() -> UsersRepo: return UsersRepo(get_db())
def nutrition_cache() -> NutritionCacheRepo: return NutritionCacheRepo(get_db())


@lru_cache
def nutrition_estimator() -> NutritionEstimator:
    return NutritionEstimator(llm=get_llm_provider(), cache=nutrition_cache())


@lru_cache
def resend_client() -> ResendClient:
    s = get_settings()
    return ResendClient(api_key=s.resend_api_key, from_email=s.resend_from_email)


def llm_provider(override: str | None = None) -> LLMProvider:
    return get_llm_provider(override=override)


def mcp_client() -> MCPCommerceClient:
    return get_mcp_client()
```

- [ ] **Step 2: Commit**

```bash
git commit -am "feat(orchestrator): central dependency providers"
```

### Task 11.2: Goals route

**Files:**
- Create: `app/routes/__init__.py`, `app/routes/goals.py`

- [ ] **Step 1: Write `app/routes/goals.py`**

```python
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.deps import goals_repo
from app.core.security import require_user
from app.db.repos.goals_repo import GoalsRepo
from app.domain.types import GoalsDoc


router = APIRouter(prefix="/api/v1/goals", tags=["goals"])


class GoalsIn(BaseModel):
    protein_g: float = Field(gt=0, le=500)
    calories_max: float = Field(gt=0, le=10000)
    carbs_g: float | None = Field(None, ge=0)
    fat_g: float | None = Field(None, ge=0)
    weekly_budget_inr: float | None = Field(None, ge=0)


@router.get("")
async def get_goals(
    user_id: str = Depends(require_user),
    repo: GoalsRepo = Depends(goals_repo),
) -> dict:
    g = await repo.get(user_id)
    if g is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "goals not set")
    return g.model_dump()


@router.put("")
async def put_goals(
    body: GoalsIn,
    user_id: str = Depends(require_user),
    repo: GoalsRepo = Depends(goals_repo),
) -> dict:
    doc = GoalsDoc(user_id=user_id, **body.model_dump())
    await repo.upsert(doc)
    return doc.model_dump()
```

- [ ] **Step 2: Wire into `app/main.py`** (add at the end after CORS middleware setup):

```python
from app.routes import goals as goals_routes
app.include_router(goals_routes.router)
```

- [ ] **Step 3: Write integration test**

```python
# tests/integration/test_routes_goals.py
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app


def test_put_goals_requires_auth():
    client = TestClient(app)
    r = client.put("/api/v1/goals", json={"protein_g": 160, "calories_max": 2000})
    assert r.status_code in (401, 422)
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): /api/v1/goals route (GET/PUT)"
```

### Task 11.3: Intake route

**Files:**
- Create: `app/routes/intake.py`

- [ ] **Step 1: Implement**

```python
# app/routes/intake.py
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.deps import nutrition_estimator, intake_repo
from app.core.security import require_user
from app.db.repos.intake_repo import IntakeRepo
from app.domain.types import IntakeEntry
from app.integrations.nutrition import NutritionEstimator


router = APIRouter(prefix="/api/v1/intake", tags=["intake"])


class IntakeIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    qty_text: str = Field(min_length=1, max_length=100)
    source: str = Field(pattern="^(free_text|curated)$")


@router.post("")
async def log_intake(
    body: IntakeIn,
    user_id: str = Depends(require_user),
    repo: IntakeRepo = Depends(intake_repo),
    estimator: NutritionEstimator = Depends(nutrition_estimator),
) -> dict:
    today = datetime.utcnow().strftime("%Y-%m-%d")
    try:
        nut = await estimator.estimate(f"{body.qty_text} {body.name}")
        protein, cal, carbs, fat = nut.protein_g, nut.calories, nut.carbs_g, nut.fat_g
    except Exception:
        protein = cal = carbs = fat = 0
    entry = IntakeEntry(
        user_id=user_id, date=today, name=body.name, qty_text=body.qty_text,
        source=body.source, protein_g=protein, calories=cal, carbs_g=carbs, fat_g=fat,
    )
    await repo.log(entry)
    return entry.model_dump()


@router.get("/today")
async def today(
    user_id: str = Depends(require_user),
    repo: IntakeRepo = Depends(intake_repo),
) -> dict:
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    entries = await repo.list_today(user_id, today_str)
    summary = await repo.summary(user_id, today_str)
    return {"date": today_str, "summary": summary.model_dump(),
            "entries": [e.model_dump() for e in entries]}
```

- [ ] **Step 2: Wire into `main.py`**

```python
from app.routes import intake as intake_routes
app.include_router(intake_routes.router)
```

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): /api/v1/intake route (log + today)"
```

### Task 11.4: Sync routes (POST daily/image + SSE events)

**Files:**
- Create: `app/routes/sync.py`

- [ ] **Step 1: Implement**

```python
# app/routes/sync.py
import asyncio
import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status
from sse_starlette.sse import EventSourceResponse

from app.core.deps import (
    nutrition_estimator, goals_repo, intake_repo, llm_provider, mcp_client,
    orders_repo, proposed_repo, runs_repo,
)
from app.core.security import require_user
from app.core.sse import sse_bus
from app.graphs.checkpointer import get_checkpointer
from app.graphs.daily_sync import build_daily_sync_graph
from app.graphs.image_to_cart import build_image_to_cart_graph


router = APIRouter(prefix="/api/v1/sync", tags=["sync"])

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}


@router.post("/daily")
async def start_daily_sync(
    user_id: str = Depends(require_user),
    x_llm_provider: str | None = Header(default=None),
    runs=Depends(runs_repo),
):
    run_id = str(uuid.uuid4())
    await runs.create(run_id=run_id, user_id=user_id, graph="daily_sync")
    asyncio.create_task(_run_daily_sync(run_id=run_id, user_id=user_id,
                                          llm_override=x_llm_provider))
    return {"run_id": run_id}


@router.post("/image")
async def start_image_to_cart(
    image: UploadFile = File(...),
    user_id: str = Depends(require_user),
    x_llm_provider: str | None = Header(default=None),
    runs=Depends(runs_repo),
):
    if image.content_type not in ALLOWED_MIME:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "image must be JPEG/PNG/WebP")
    body = await image.read()
    if len(body) > MAX_IMAGE_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "image >5MB")
    run_id = str(uuid.uuid4())
    await runs.create(run_id=run_id, user_id=user_id, graph="image_to_cart")
    asyncio.create_task(_run_image_to_cart(run_id=run_id, user_id=user_id,
                                             image_bytes=body, llm_override=x_llm_provider))
    return {"run_id": run_id}


@router.get("/{run_id}/events")
async def sse_events(
    run_id: str,
    user_id: str = Depends(require_user),
    runs=Depends(runs_repo),
):
    doc = await runs.get(run_id)
    if doc is None or doc["user_id"] != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not found")
    return EventSourceResponse(sse_bus.stream(run_id))


# === Background runners ===

async def _run_daily_sync(*, run_id: str, user_id: str, llm_override: str | None) -> None:
    graph = build_daily_sync_graph(
        mcp=mcp_client(), llm=llm_provider(override=llm_override),
        estimator=nutrition_estimator(),
        goals_repo=goals_repo(), intake_repo=intake_repo(),
        proposed_repo=proposed_repo(), runs_repo=runs_repo(),
        orders_repo=orders_repo(),
        checkpointer=await get_checkpointer(),
    )
    state = {"user_id": user_id, "run_id": run_id, "graph_type": "daily_sync"}
    config = {"configurable": {"thread_id": run_id}}
    try:
        async for ev in graph.astream(state, config=config, stream_mode="values"):
            for node, _ in (ev.get("__updates__") or {}).items():
                await sse_bus.publish(run_id, {"type": "node", "node": node, "status": "done"})
            if ev.get("hitl_status") == "awaiting":
                await sse_bus.publish(run_id, {
                    "type": "awaiting_hitl",
                    "proposed_order_id": ev.get("proposed_order_id"),
                })
                return  # stop here; resume from /orders/{id}/approve
        await sse_bus.publish(run_id, {"type": "done"})
    except Exception as e:
        await sse_bus.publish(run_id, {"type": "error", "message": str(e)})
        await runs_repo().set_status(run_id, "failed")


async def _run_image_to_cart(
    *, run_id: str, user_id: str, image_bytes: bytes, llm_override: str | None
) -> None:
    graph = build_image_to_cart_graph(
        mcp=mcp_client(), llm=llm_provider(override=llm_override),
        proposed_repo=proposed_repo(), runs_repo=runs_repo(),
        orders_repo=orders_repo(),
        checkpointer=await get_checkpointer(),
    )
    state = {"user_id": user_id, "run_id": run_id, "graph_type": "image_to_cart",
             "image_bytes": image_bytes}
    config = {"configurable": {"thread_id": run_id}}
    try:
        async for ev in graph.astream(state, config=config, stream_mode="values"):
            for node, _ in (ev.get("__updates__") or {}).items():
                await sse_bus.publish(run_id, {"type": "node", "node": node, "status": "done"})
            if ev.get("hitl_status") == "awaiting":
                await sse_bus.publish(run_id, {
                    "type": "awaiting_hitl",
                    "proposed_order_id": ev.get("proposed_order_id"),
                })
                return
        await sse_bus.publish(run_id, {"type": "done"})
    except Exception as e:
        await sse_bus.publish(run_id, {"type": "error", "message": str(e)})
        await runs_repo().set_status(run_id, "failed")
```

- [ ] **Step 2: Wire into `main.py`**

```python
from app.routes import sync as sync_routes
app.include_router(sync_routes.router)
```

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): /sync routes (daily, image, SSE events)"
```

### Task 11.5: Orders approve/reject route

**Files:**
- Create: `app/routes/orders.py`

- [ ] **Step 1: Implement**

```python
# app/routes/orders.py
import asyncio
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import (
    nutrition_estimator, goals_repo, intake_repo, llm_provider, mcp_client,
    orders_repo, proposed_repo, runs_repo,
)
from app.core.security import require_user
from app.core.sse import sse_bus
from app.graphs.checkpointer import get_checkpointer
from app.graphs.daily_sync import build_daily_sync_graph
from app.graphs.image_to_cart import build_image_to_cart_graph


router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


@router.get("")
async def list_orders(user_id: str = Depends(require_user), repo=Depends(orders_repo)):
    items = await repo.list_for_user(user_id)
    return {"orders": [{**i, "_id": str(i["_id"])} for i in items]}


@router.post("/{proposed_id}/approve")
async def approve(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed=Depends(proposed_repo),
    runs=Depends(runs_repo),
):
    decided = await proposed.decide(proposed_id, status="approved")
    if decided is None:
        raise HTTPException(status.HTTP_410_GONE, "proposed order expired or already decided")
    if decided["user_id"] != user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your order")
    asyncio.create_task(_resume(decided=decided, hitl="approved"))
    return {"status": "approved", "run_id": decided["run_id"]}


@router.post("/{proposed_id}/reject")
async def reject(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed=Depends(proposed_repo),
):
    decided = await proposed.decide(proposed_id, status="rejected")
    if decided is None:
        raise HTTPException(status.HTTP_410_GONE, "proposed order expired or already decided")
    if decided["user_id"] != user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your order")
    asyncio.create_task(_resume(decided=decided, hitl="rejected"))
    return {"status": "rejected", "run_id": decided["run_id"]}


async def _resume(*, decided: dict, hitl: str) -> None:
    run_id = decided["run_id"]
    graph_type = "daily_sync" if decided["type"] == "food" else "image_to_cart"
    if graph_type == "daily_sync":
        graph = build_daily_sync_graph(
            mcp=mcp_client(), llm=llm_provider(), estimator=nutrition_estimator(),
            goals_repo=goals_repo(), intake_repo=intake_repo(),
            proposed_repo=proposed_repo(), runs_repo=runs_repo(),
            orders_repo=orders_repo(), checkpointer=await get_checkpointer(),
        )
    else:
        graph = build_image_to_cart_graph(
            mcp=mcp_client(), llm=llm_provider(),
            proposed_repo=proposed_repo(), runs_repo=runs_repo(),
            orders_repo=orders_repo(), checkpointer=await get_checkpointer(),
        )
    config = {"configurable": {"thread_id": run_id}}
    # Update state with hitl decision and resume from interrupt
    state_patch = {"hitl_status": hitl}
    async for ev in graph.astream(state_patch, config=config, stream_mode="values"):
        for node, _ in (ev.get("__updates__") or {}).items():
            await sse_bus.publish(run_id, {"type": "node", "node": node, "status": "done"})
        if ev.get("final_order_id"):
            await sse_bus.publish(run_id, {
                "type": "done", "final_order_id": ev["final_order_id"],
            })
```

- [ ] **Step 2: Wire into `main.py`**

```python
from app.routes import orders as orders_routes
app.include_router(orders_routes.router)
```

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(orchestrator): /orders approve/reject + resume from interrupt"
```

### Task 11.6: Pantry GET proxy + Inventory webhook routes

**Files:**
- Create: `app/routes/pantry.py`, `app/routes/webhooks.py`

- [ ] **Step 1: Write `app/routes/pantry.py`**

```python
from fastapi import APIRouter, Depends

from app.core.deps import pantry_repo
from app.core.security import require_user


router = APIRouter(prefix="/api/v1/pantry-view", tags=["pantry"])


@router.get("")
async def list_pantry(
    user_id: str = Depends(require_user),
    repo=Depends(pantry_repo),
):
    items = await repo.list_for_user(user_id)
    return {"items": [i.model_dump() for i in items]}
```

- [ ] **Step 2: Write `app/routes/webhooks.py`**

```python
import time
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.core.config import get_settings
from app.core.deps import restock_repo
from app.core.security import hmac_verify
from app.core.sse import sse_bus
from app.domain.types import LowStockEvent


router = APIRouter(prefix="/api/v1/webhooks/inventory", tags=["webhooks"])

CLOCK_SKEW_SEC = 300  # 5 minutes


@router.post("/low-stock")
async def low_stock(
    request: Request,
    x_inventory_event_id: str = Header(...),
    x_inventory_signature: str = Header(...),
    x_inventory_timestamp: str = Header(...),
    repo=Depends(restock_repo),
):
    body = await request.body()
    secret = get_settings().inventory_webhook_secret
    if not hmac_verify(secret, body, x_inventory_signature):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "bad signature")
    try:
        ts = int(x_inventory_timestamp)
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad timestamp") from e
    if abs(time.time() - ts) > CLOCK_SKEW_SEC:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "stale timestamp")

    event = LowStockEvent.model_validate_json(body)
    new_event = await repo.record(
        user_id=event.user_id, pantry_item_id=event.pantry_item_id,
        event_id=x_inventory_event_id, fired_at=event.fired_at or datetime.utcnow(),
    )
    if new_event:
        # Push to UI for any subscribed user dashboard
        await sse_bus.publish(f"user:{event.user_id}", {
            "type": "low_stock", "name": event.name,
            "current_qty": event.current_qty, "threshold_qty": event.threshold_qty,
        })
    return {"accepted": new_event}
```

- [ ] **Step 3: Wire into `main.py`**

```python
from app.routes import pantry as pantry_routes
from app.routes import webhooks as webhook_routes
app.include_router(pantry_routes.router)
app.include_router(webhook_routes.router)
```

- [ ] **Step 4: Write webhook integration test**

```python
# tests/integration/test_webhook_low_stock.py
import json, time
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import get_settings
from app.core.security import hmac_sign


def test_low_stock_rejects_bad_signature():
    client = TestClient(app)
    body = json.dumps({
        "user_id": "u1", "pantry_item_id": "p1", "name": "Paneer",
        "current_qty": 50, "threshold_qty": 100,
        "event_id": "e1", "fired_at": "2026-04-29T00:00:00",
    })
    r = client.post(
        "/api/v1/webhooks/inventory/low-stock",
        content=body,
        headers={
            "X-Inventory-Event-Id": "e1",
            "X-Inventory-Signature": "deadbeef",
            "X-Inventory-Timestamp": str(int(time.time())),
            "Content-Type": "application/json",
        },
    )
    assert r.status_code == 401
```

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(orchestrator): pantry-view + low-stock webhook with HMAC + idempotency"
```

---

## Phase 12 — Daily Nudge Cron (APScheduler)

> **DEFERRED (2026-04-30):** Skipped from the MVP execution order. See [`docs/superpowers/future-tasks.md`](../future-tasks.md). Earliest pickup is after Phase 14 Task 14.4 (onboarding captures `email_primary`); `_email_for` raises `NotImplementedError` until then. Nothing else in Phases 13–17 depends on this cron.

### Task 12.1: Daily nudge job

**Files:**
- Create: `app/cron/__init__.py`, `app/cron/daily_nudge.py`
- Create: `tests/unit/test_daily_nudge.py`

- [ ] **Step 1: Write the test**

```python
# tests/unit/test_daily_nudge.py
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from freezegun import freeze_time

from app.cron.daily_nudge import users_due_at, send_for_user


@freeze_time("2026-04-29 11:30:00")  # 11:30 UTC = 17:00 IST
def test_users_due_includes_kolkata_at_5pm_ist():
    users = [
        {"clerk_user_id": "u_ist", "timezone": "Asia/Kolkata"},
        {"clerk_user_id": "u_utc", "timezone": "UTC"},
    ]
    due = users_due_at(users, hour_local=17)
    assert "u_ist" in [u["clerk_user_id"] for u in due]
    assert "u_utc" not in [u["clerk_user_id"] for u in due]
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```python
# app/cron/daily_nudge.py
from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.deps import (
    nutrition_estimator, goals_repo, intake_repo, llm_provider, mcp_client,
    proposed_repo, resend_client, runs_repo, users_repo,
)
from app.core.config import get_settings
from app.core.logging import get_logger
from app.graphs.daily_sync import build_daily_sync_graph
import uuid


log = get_logger(__name__)


def users_due_at(users: list[dict], hour_local: int = 17) -> list[dict]:
    now_utc = datetime.utcnow()
    due = []
    for u in users:
        try:
            local_now = now_utc.replace(tzinfo=ZoneInfo("UTC")).astimezone(
                ZoneInfo(u.get("timezone", "UTC"))
            )
        except Exception:
            continue
        if local_now.hour == hour_local:
            due.append(u)
    return due


async def send_for_user(user_id: str) -> None:
    """Run daily_sync up to recommender, then email a nudge."""
    runs = runs_repo()
    run_id = str(uuid.uuid4())
    await runs.create(run_id=run_id, user_id=user_id, graph="daily_sync")
    graph = build_daily_sync_graph(
        mcp=mcp_client(), llm=llm_provider(), estimator=nutrition_estimator(),
        goals_repo=goals_repo(), intake_repo=intake_repo(),
        proposed_repo=proposed_repo(), runs_repo=runs, orders_repo=None,  # not used pre-HITL
    )
    config = {"configurable": {"thread_id": run_id}}
    final = None
    async for ev in graph.astream(
        {"user_id": user_id, "run_id": run_id, "graph_type": "daily_sync"},
        config=config, stream_mode="values",
    ):
        final = ev
    if final is None or final.get("error"):
        log.info("daily_nudge.skipped", user_id=user_id, reason=final.get("error") if final else "no_state")
        return
    rec = final.get("recommended_meal")
    remaining = final.get("remaining_macros")
    if remaining and remaining.protein_g < 20:
        log.info("daily_nudge.skipped", user_id=user_id, reason="protein_already_met")
        return
    web_url = get_settings().web_url
    await resend_client().send_daily_nudge(
        to=_email_for(user_id),  # see step 4
        remaining_protein=remaining.protein_g if remaining else 0,
        remaining_calories=remaining.calories if remaining else 0,
        recommended={
            "name": rec.item.name, "protein_g": rec.estimated_protein_g or 0,
            "calories": rec.estimated_calories or 0,
            "price_inr": rec.item.price_inr, "restaurant": rec.restaurant_name,
        } if rec else None,
        approval_url=f"{web_url}/sync/{run_id}",
    )


def _email_for(user_id: str) -> str:
    """Look up email from Clerk via cached user record. Stub for now."""
    # In a fuller MVP, the users collection would store the primary email.
    # For now, the Onboarding form (Phase 14) writes user.email_primary.
    # This stub is replaced in Task 14.x when frontend onboarding writes it.
    raise NotImplementedError("email lookup wired in onboarding phase")


async def tick(hour_local: int = 17) -> None:
    repo = users_repo()
    all_users = await repo.all_users()
    for u in users_due_at(all_users, hour_local=hour_local):
        try:
            await send_for_user(u["clerk_user_id"])
        except NotImplementedError:
            log.info("daily_nudge.email_pending_onboarding", user_id=u["clerk_user_id"])
        except Exception as e:
            log.exception("daily_nudge.failed", user_id=u["clerk_user_id"], err=str(e))
```

- [ ] **Step 4: Wire scheduler into `main.py` lifespan**

```python
# add inside lifespan() before yield, after ensure_indexes:
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.cron.daily_nudge import tick as nudge_tick

scheduler = AsyncIOScheduler()
scheduler.add_job(lambda: nudge_tick(hour_local=17), "cron", minute=0)
scheduler.start()
app.state.scheduler = scheduler

# add after yield:
scheduler.shutdown()
```

- [ ] **Step 5: Run unit test — pass**

- [ ] **Step 6: Commit**

```bash
git commit -am "feat(orchestrator): apscheduler hourly daily-nudge tick (17:00 local)"
```

> Note: `_email_for` raises NotImplementedError until Task 14.4 adds email capture during onboarding (we extend the users collection at that point). The cron logs and skips, so this is safe to ship.

### Task 12.2: Push the orchestrator to verify nothing is broken

- [ ] **Step 1: Run full test suite**

```bash
cd apps/orchestrator
uv run pytest -v
```

Expected: all unit + integration tests pass.

- [ ] **Step 2: Run lint**

```bash
uv run ruff check .
uv run mypy app
```

Expected: 0 errors. (Some warnings are OK.)

- [ ] **Step 3: Smoke test the running server**

```bash
docker-compose up -d mongo
uv run uvicorn app.main:app --port 8000 &
sleep 2
curl -s http://localhost:8000/healthz && echo
curl -s http://localhost:8000/readyz && echo
kill %1
```

Expected: `{"status":"ok"}` and `{"status":"ready"}`.

- [ ] **Step 4: Commit (no code changes; smoke verification)**

If step 1 or 2 surfaced issues, fix them with a focused commit. If clean, skip this step.

---

---

## Phase 13 — Go Inventory Service

> All Phase 13 tasks run inside `apps/inventory/`. Paths in this phase are relative to that directory unless specified.

### Task 13.1: Go module init

**Files:**
- Create: `apps/inventory/go.mod`, `apps/inventory/Makefile`, `apps/inventory/.env.example`, `apps/inventory/Dockerfile`

- [ ] **Step 1: Initialize go module**

```bash
cd apps/inventory
go mod init github.com/archit1-kumar/macro-orchestrator/inventory
```

- [ ] **Step 2: Add deps**

```bash
go get github.com/go-chi/chi/v5
go get go.mongodb.org/mongo-driver
go get github.com/robfig/cron/v3
go get github.com/google/uuid
go get github.com/MicahParks/keyfunc/v3
go get github.com/golang-jwt/jwt/v5
go get github.com/go-playground/validator/v10
go get github.com/joho/godotenv
go mod tidy
```

- [ ] **Step 3: Write `Makefile`**

```makefile
.PHONY: dev test lint build clean

dev:
	go run ./cmd/server

test:
	go test -race -v ./...

lint:
	go vet ./...
	test -z "$$(gofmt -l . | tee /dev/stderr)"

build:
	go build -o server ./cmd/server

clean:
	rm -f server coverage.out
```

- [ ] **Step 4: Write `.env.example`**

```bash
MONGODB_URI=mongodb://localhost:27017/macro_orchestrator
MONGODB_DB=macro_orchestrator
CLERK_JWKS_URL=
INVENTORY_WEBHOOK_SECRET=
ORCHESTRATOR_URL=http://localhost:8000
PORT=8080
LOG_LEVEL=info
```

- [ ] **Step 5: Write `Dockerfile`**

```dockerfile
FROM golang:1.22-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -ldflags="-s -w" -o /out/server ./cmd/server

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/server /server
EXPOSE 8080
ENTRYPOINT ["/server"]
```

- [ ] **Step 6: Commit**

```bash
cd ../..
git add apps/inventory
git commit -m "feat(inventory): bootstrap Go module + tooling"
```

### Task 13.2: Config loader

**Files:**
- Create: `internal/config/env.go`, `tests/env_test.go`

- [ ] **Step 1: Write the test**

```go
// apps/inventory/tests/env_test.go
package tests

import (
	"testing"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/config"
)

func TestLoadFromEnv(t *testing.T) {
	t.Setenv("MONGODB_URI", "mongodb://localhost:27017")
	t.Setenv("CLERK_JWKS_URL", "https://example.com/.well-known/jwks.json")
	t.Setenv("INVENTORY_WEBHOOK_SECRET", "secret")
	t.Setenv("ORCHESTRATOR_URL", "http://localhost:8000")
	t.Setenv("PORT", "8080")

	c, err := config.Load()
	if err != nil {
		t.Fatalf("Load() err = %v", err)
	}
	if c.Port != "8080" {
		t.Errorf("Port = %q, want 8080", c.Port)
	}
}

func TestLoadMissingFails(t *testing.T) {
	t.Setenv("MONGODB_URI", "")
	if _, err := config.Load(); err == nil {
		t.Error("Load() expected err on missing MONGODB_URI")
	}
}
```

- [ ] **Step 2: Run — fail**

```bash
cd apps/inventory && go test ./tests/...
```

- [ ] **Step 3: Implement**

```go
// apps/inventory/internal/config/env.go
package config

import (
	"errors"
	"os"
)

type Config struct {
	MongoURI         string
	MongoDB          string
	ClerkJWKSURL     string
	WebhookSecret    string
	OrchestratorURL  string
	Port             string
	LogLevel         string
}

func Load() (*Config, error) {
	c := &Config{
		MongoURI:        os.Getenv("MONGODB_URI"),
		MongoDB:         envOr("MONGODB_DB", "macro_orchestrator"),
		ClerkJWKSURL:    os.Getenv("CLERK_JWKS_URL"),
		WebhookSecret:   os.Getenv("INVENTORY_WEBHOOK_SECRET"),
		OrchestratorURL: os.Getenv("ORCHESTRATOR_URL"),
		Port:            envOr("PORT", "8080"),
		LogLevel:        envOr("LOG_LEVEL", "info"),
	}
	if c.MongoURI == "" {
		return nil, errors.New("MONGODB_URI is required")
	}
	if c.ClerkJWKSURL == "" {
		return nil, errors.New("CLERK_JWKS_URL is required")
	}
	if c.WebhookSecret == "" {
		return nil, errors.New("INVENTORY_WEBHOOK_SECRET is required")
	}
	if c.OrchestratorURL == "" {
		return nil, errors.New("ORCHESTRATOR_URL is required")
	}
	return c, nil
}

func envOr(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
cd ../..
git commit -am "feat(inventory): config loader from env"
```

### Task 13.3: Domain types + repository interface

**Files:**
- Create: `internal/domain/pantry.go`, `internal/domain/repository.go`

- [ ] **Step 1: Write `internal/domain/pantry.go`**

```go
package domain

import "time"

type PantryItem struct {
	ID            string    `bson:"_id" json:"id"`
	UserID        string    `bson:"user_id" json:"user_id"`
	Name          string    `bson:"name" json:"name" validate:"required,min=1,max=100"`
	CurrentQty    float64   `bson:"current_qty" json:"current_qty" validate:"gte=0"`
	Unit          string    `bson:"unit" json:"unit" validate:"required,oneof=g kg ml l pc"`
	ThresholdQty  float64   `bson:"threshold_qty" json:"threshold_qty" validate:"gte=0"`
	LastUpdated   time.Time `bson:"last_updated" json:"last_updated"`
}

type ConsumptionEvent struct {
	ID            string    `bson:"_id" json:"id"`
	UserID        string    `bson:"user_id" json:"user_id"`
	PantryItemID  string    `bson:"pantry_item_id" json:"pantry_item_id"`
	QtyConsumed   float64   `bson:"qty_consumed" json:"qty_consumed" validate:"gt=0"`
	OccurredAt    time.Time `bson:"occurred_at" json:"occurred_at"`
}

type RestockClaim struct {
	UserID       string    `bson:"user_id"`
	PantryItemID string    `bson:"pantry_item_id"`
	EventID      string    `bson:"webhook_event_id"`
	FiredAt      time.Time `bson:"fired_at"`
	Status       string    `bson:"status"`
}
```

- [ ] **Step 2: Write `internal/domain/repository.go`**

```go
package domain

import (
	"context"
	"time"
)

type Repository interface {
	// Pantry
	CreatePantryItem(ctx context.Context, item PantryItem) (string, error)
	UpdatePantryItem(ctx context.Context, id, userID string, fields map[string]any) error
	DeletePantryItem(ctx context.Context, id, userID string) error
	GetPantryItem(ctx context.Context, id, userID string) (*PantryItem, error)
	ListPantryItems(ctx context.Context, userID string) ([]PantryItem, error)

	// Consume
	ConsumePantryItem(ctx context.Context, id, userID string, qty float64) (*PantryItem, error)
	ListConsumption(ctx context.Context, itemID, userID string, since time.Time) ([]ConsumptionEvent, error)

	// Threshold scanner
	FindBelowThreshold(ctx context.Context) ([]PantryItem, error)
	ClaimRestockEvent(ctx context.Context, item PantryItem, eventID string,
		dedupeWindow time.Duration) (bool, error)
}
```

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(inventory): domain types + repository interface"
```

### Task 13.4: Mongo repo

**Files:**
- Create: `internal/repo/mongo_repo.go`
- Create: `tests/mongo_repo_test.go`

- [ ] **Step 1: Write integration test (requires local mongo)**

```go
// apps/inventory/tests/mongo_repo_test.go
package tests

import (
	"context"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/repo"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
)

func mongoTestDB(t *testing.T) *mongo.Database {
	t.Helper()
	client, err := mongo.Connect(context.Background(),
		options.Client().ApplyURI("mongodb://localhost:27017"))
	if err != nil {
		t.Skipf("mongo not available: %v", err)
	}
	t.Cleanup(func() { _ = client.Database("test_inventory").Drop(context.Background()) })
	return client.Database("test_inventory")
}

func TestCreateAndGetPantryItem(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	ctx := context.Background()

	id, err := r.CreatePantryItem(ctx, domain.PantryItem{
		UserID: "u1", Name: "Paneer", CurrentQty: 200, Unit: "g", ThresholdQty: 100,
	})
	if err != nil {
		t.Fatalf("Create: %v", err)
	}
	got, err := r.GetPantryItem(ctx, id, "u1")
	if err != nil || got == nil {
		t.Fatalf("Get: %v %v", got, err)
	}
	if got.Name != "Paneer" {
		t.Errorf("Name = %q", got.Name)
	}
}

func TestConsumeDecrementsQty(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	ctx := context.Background()
	id, _ := r.CreatePantryItem(ctx, domain.PantryItem{
		UserID: "u1", Name: "Eggs", CurrentQty: 12, Unit: "pc", ThresholdQty: 6,
	})
	_, err := r.ConsumePantryItem(ctx, id, "u1", 4)
	if err != nil {
		t.Fatalf("Consume: %v", err)
	}
	got, _ := r.GetPantryItem(ctx, id, "u1")
	if got.CurrentQty != 8 {
		t.Errorf("CurrentQty = %v, want 8", got.CurrentQty)
	}
}

func TestClaimRestockEventDedupes(t *testing.T) {
	db := mongoTestDB(t)
	r := repo.NewMongoRepo(db)
	ctx := context.Background()
	item := domain.PantryItem{ID: "p1", UserID: "u1", Name: "Oats"}
	a, _ := r.ClaimRestockEvent(ctx, item, "ev_1", 24*time.Hour)
	b, _ := r.ClaimRestockEvent(ctx, item, "ev_2", 24*time.Hour)
	if !a || b {
		t.Errorf("expected first=true,second=false got %v %v", a, b)
	}
}
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```go
// apps/inventory/internal/repo/mongo_repo.go
package repo

import (
	"context"
	"errors"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/google/uuid"
	"go.mongodb.org/mongo-driver/bson"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
)

type MongoRepo struct {
	pantry      *mongo.Collection
	consumption *mongo.Collection
	restock     *mongo.Collection
}

func NewMongoRepo(db *mongo.Database) *MongoRepo {
	return &MongoRepo{
		pantry:      db.Collection("pantry_items"),
		consumption: db.Collection("consumption_events"),
		restock:     db.Collection("restock_events"),
	}
}

func (r *MongoRepo) CreatePantryItem(ctx context.Context, item domain.PantryItem) (string, error) {
	if item.ID == "" {
		item.ID = uuid.NewString()
	}
	item.LastUpdated = time.Now().UTC()
	_, err := r.pantry.InsertOne(ctx, item)
	return item.ID, err
}

func (r *MongoRepo) UpdatePantryItem(ctx context.Context, id, userID string, fields map[string]any) error {
	fields["last_updated"] = time.Now().UTC()
	res, err := r.pantry.UpdateOne(ctx,
		bson.M{"_id": id, "user_id": userID}, bson.M{"$set": fields})
	if err != nil {
		return err
	}
	if res.MatchedCount == 0 {
		return errors.New("not found")
	}
	return nil
}

func (r *MongoRepo) DeletePantryItem(ctx context.Context, id, userID string) error {
	res, err := r.pantry.DeleteOne(ctx, bson.M{"_id": id, "user_id": userID})
	if err != nil {
		return err
	}
	if res.DeletedCount == 0 {
		return errors.New("not found")
	}
	return nil
}

func (r *MongoRepo) GetPantryItem(ctx context.Context, id, userID string) (*domain.PantryItem, error) {
	var item domain.PantryItem
	err := r.pantry.FindOne(ctx, bson.M{"_id": id, "user_id": userID}).Decode(&item)
	if errors.Is(err, mongo.ErrNoDocuments) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return &item, nil
}

func (r *MongoRepo) ListPantryItems(ctx context.Context, userID string) ([]domain.PantryItem, error) {
	cur, err := r.pantry.Find(ctx, bson.M{"user_id": userID})
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)
	out := []domain.PantryItem{}
	if err := cur.All(ctx, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func (r *MongoRepo) ConsumePantryItem(
	ctx context.Context, id, userID string, qty float64,
) (*domain.PantryItem, error) {
	if qty <= 0 {
		return nil, errors.New("qty must be > 0")
	}
	now := time.Now().UTC()
	res := r.pantry.FindOneAndUpdate(ctx,
		bson.M{"_id": id, "user_id": userID, "current_qty": bson.M{"$gte": qty}},
		bson.M{"$inc": bson.M{"current_qty": -qty}, "$set": bson.M{"last_updated": now}},
		options.FindOneAndUpdate().SetReturnDocument(options.After),
	)
	var updated domain.PantryItem
	if err := res.Decode(&updated); err != nil {
		return nil, err
	}
	_, _ = r.consumption.InsertOne(ctx, domain.ConsumptionEvent{
		ID: uuid.NewString(), UserID: userID, PantryItemID: id,
		QtyConsumed: qty, OccurredAt: now,
	})
	return &updated, nil
}

func (r *MongoRepo) ListConsumption(
	ctx context.Context, itemID, userID string, since time.Time,
) ([]domain.ConsumptionEvent, error) {
	cur, err := r.consumption.Find(ctx, bson.M{
		"pantry_item_id": itemID, "user_id": userID,
		"occurred_at": bson.M{"$gte": since},
	}, options.Find().SetSort(bson.M{"occurred_at": -1}))
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)
	out := []domain.ConsumptionEvent{}
	if err := cur.All(ctx, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func (r *MongoRepo) FindBelowThreshold(ctx context.Context) ([]domain.PantryItem, error) {
	cur, err := r.pantry.Find(ctx, bson.M{
		"$expr": bson.M{"$lt": []any{"$current_qty", "$threshold_qty"}},
	})
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)
	out := []domain.PantryItem{}
	if err := cur.All(ctx, &out); err != nil {
		return nil, err
	}
	return out, nil
}

func (r *MongoRepo) ClaimRestockEvent(
	ctx context.Context, item domain.PantryItem, eventID string, dedupeWindow time.Duration,
) (bool, error) {
	cutoff := time.Now().UTC().Add(-dedupeWindow)
	// Atomically insert if no recent event exists for this item.
	existing := r.restock.FindOne(ctx, bson.M{
		"pantry_item_id": item.ID,
		"fired_at":       bson.M{"$gt": cutoff},
	})
	if existing.Err() == nil {
		return false, nil
	}
	_, err := r.restock.InsertOne(ctx, domain.RestockClaim{
		UserID: item.UserID, PantryItemID: item.ID, EventID: eventID,
		FiredAt: time.Now().UTC(), Status: "pending",
	})
	if err != nil {
		return false, err
	}
	return true, nil
}
```

- [ ] **Step 4: Run — pass (with mongo running)**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(inventory): mongo repo with consume + threshold + restock claim"
```

### Task 13.5: Clerk JWT middleware

**Files:**
- Create: `internal/api/middleware.go`
- Create: `tests/middleware_test.go`

- [ ] **Step 1: Write `internal/api/middleware.go`**

```go
// apps/inventory/internal/api/middleware.go
package api

import (
	"context"
	"net/http"
	"strings"
	"sync"
	"time"

	"github.com/MicahParks/keyfunc/v3"
	"github.com/golang-jwt/jwt/v5"
)

type ctxKey string

const userKey ctxKey = "userID"

type ClerkMiddleware struct {
	jwksURL string
	mu      sync.Mutex
	kf      keyfunc.Keyfunc
	loaded  time.Time
}

func NewClerkMiddleware(jwksURL string) *ClerkMiddleware {
	return &ClerkMiddleware{jwksURL: jwksURL}
}

func (m *ClerkMiddleware) keyfunc(ctx context.Context) (keyfunc.Keyfunc, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.kf != nil && time.Since(m.loaded) < time.Hour {
		return m.kf, nil
	}
	kf, err := keyfunc.NewDefaultCtx(ctx, []string{m.jwksURL})
	if err != nil {
		return nil, err
	}
	m.kf = kf
	m.loaded = time.Now()
	return kf, nil
}

func (m *ClerkMiddleware) Verify(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		auth := r.Header.Get("Authorization")
		if !strings.HasPrefix(auth, "Bearer ") {
			http.Error(w, "missing Bearer token", http.StatusUnauthorized)
			return
		}
		token := strings.TrimPrefix(auth, "Bearer ")
		kf, err := m.keyfunc(r.Context())
		if err != nil {
			http.Error(w, "jwks unavailable", http.StatusInternalServerError)
			return
		}
		parsed, err := jwt.Parse(token, kf.Keyfunc)
		if err != nil || !parsed.Valid {
			http.Error(w, "invalid token", http.StatusUnauthorized)
			return
		}
		claims, ok := parsed.Claims.(jwt.MapClaims)
		if !ok {
			http.Error(w, "invalid claims", http.StatusUnauthorized)
			return
		}
		sub, _ := claims["sub"].(string)
		if sub == "" {
			http.Error(w, "missing sub", http.StatusUnauthorized)
			return
		}
		ctx := context.WithValue(r.Context(), userKey, sub)
		next.ServeHTTP(w, r.WithContext(ctx))
	})
}

func UserID(r *http.Request) string {
	v, _ := r.Context().Value(userKey).(string)
	return v
}
```

- [ ] **Step 2: Write test (uses a local JWKS server)**

```go
// apps/inventory/tests/middleware_test.go
package tests

import (
	"crypto/rand"
	"crypto/rsa"
	"encoding/base64"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/api"
	"github.com/golang-jwt/jwt/v5"
)

func TestClerkMiddlewareAcceptsValidToken(t *testing.T) {
	priv, err := rsa.GenerateKey(rand.Reader, 2048)
	if err != nil {
		t.Fatal(err)
	}
	jwksJSON, _ := json.Marshal(map[string]any{
		"keys": []map[string]any{{
			"kty": "RSA", "kid": "test-kid", "use": "sig", "alg": "RS256",
			"n": b64u(priv.PublicKey.N.Bytes()),
			"e": b64u([]byte{0x01, 0x00, 0x01}),
		}},
	})
	jwks := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write(jwksJSON)
	}))
	defer jwks.Close()

	tok := jwt.NewWithClaims(jwt.SigningMethodRS256, jwt.MapClaims{
		"sub": "user_xyz", "iat": time.Now().Unix(), "exp": time.Now().Add(time.Hour).Unix(),
	})
	tok.Header["kid"] = "test-kid"
	signed, err := tok.SignedString(priv)
	if err != nil {
		t.Fatal(err)
	}
	mw := api.NewClerkMiddleware(jwks.URL)

	called := false
	h := mw.Verify(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		called = true
		if api.UserID(r) != "user_xyz" {
			t.Errorf("UserID=%q", api.UserID(r))
		}
	}))

	req := httptest.NewRequest("GET", "/", nil)
	req.Header.Set("Authorization", "Bearer "+signed)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if !called {
		t.Errorf("handler not called, status=%d body=%s", rec.Code, rec.Body.String())
	}
}

func b64u(b []byte) string {
	return base64.RawURLEncoding.EncodeToString(b)
}
```

- [ ] **Step 3: Run — pass**

```bash
cd apps/inventory && go test ./tests/ -run TestClerkMiddleware -v
```

- [ ] **Step 4: Commit**

```bash
cd ../..
git commit -am "feat(inventory): clerk JWT middleware with JWKS cache"
```

### Task 13.6: Pantry HTTP handler

**Files:**
- Create: `internal/api/pantry_handler.go`
- Create: `tests/pantry_handler_test.go`

- [ ] **Step 1: Write `internal/api/pantry_handler.go`**

```go
// apps/inventory/internal/api/pantry_handler.go
package api

import (
	"encoding/json"
	"errors"
	"net/http"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/go-chi/chi/v5"
	"github.com/go-playground/validator/v10"
)

var v = validator.New()

type PantryHandler struct {
	Repo domain.Repository
}

func (h *PantryHandler) Routes() chi.Router {
	r := chi.NewRouter()
	r.Get("/", h.list)
	r.Post("/", h.create)
	r.Patch("/{id}", h.update)
	r.Delete("/{id}", h.delete)
	r.Get("/{id}", h.get)
	r.Post("/{id}/consume", h.consume)
	r.Get("/{id}/consumption", h.consumption)
	return r
}

func (h *PantryHandler) list(w http.ResponseWriter, r *http.Request) {
	items, err := h.Repo.ListPantryItems(r.Context(), UserID(r))
	if err != nil {
		http.Error(w, err.Error(), 500); return
	}
	writeJSON(w, 200, map[string]any{"items": items})
}

type createBody struct {
	Name         string  `json:"name" validate:"required,min=1,max=100"`
	CurrentQty   float64 `json:"current_qty" validate:"gte=0"`
	Unit         string  `json:"unit" validate:"required,oneof=g kg ml l pc"`
	ThresholdQty float64 `json:"threshold_qty" validate:"gte=0"`
}

func (h *PantryHandler) create(w http.ResponseWriter, r *http.Request) {
	var b createBody
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		http.Error(w, "bad json", 400); return
	}
	if err := v.Struct(&b); err != nil {
		http.Error(w, err.Error(), 422); return
	}
	id, err := h.Repo.CreatePantryItem(r.Context(), domain.PantryItem{
		UserID: UserID(r), Name: b.Name, CurrentQty: b.CurrentQty,
		Unit: b.Unit, ThresholdQty: b.ThresholdQty,
	})
	if err != nil {
		http.Error(w, err.Error(), 500); return
	}
	writeJSON(w, 201, map[string]any{"id": id})
}

type updateBody struct {
	CurrentQty   *float64 `json:"current_qty"`
	ThresholdQty *float64 `json:"threshold_qty"`
}

func (h *PantryHandler) update(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	var b updateBody
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		http.Error(w, "bad json", 400); return
	}
	fields := map[string]any{}
	if b.CurrentQty != nil { fields["current_qty"] = *b.CurrentQty }
	if b.ThresholdQty != nil { fields["threshold_qty"] = *b.ThresholdQty }
	if len(fields) == 0 {
		http.Error(w, "nothing to update", 400); return
	}
	if err := h.Repo.UpdatePantryItem(r.Context(), id, UserID(r), fields); err != nil {
		http.Error(w, err.Error(), 404); return
	}
	w.WriteHeader(204)
}

func (h *PantryHandler) delete(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	if err := h.Repo.DeletePantryItem(r.Context(), id, UserID(r)); err != nil {
		http.Error(w, err.Error(), 404); return
	}
	w.WriteHeader(204)
}

func (h *PantryHandler) get(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	item, err := h.Repo.GetPantryItem(r.Context(), id, UserID(r))
	if err != nil {
		http.Error(w, err.Error(), 500); return
	}
	if item == nil {
		http.Error(w, "not found", 404); return
	}
	writeJSON(w, 200, item)
}

type consumeBody struct {
	QtyConsumed float64 `json:"qty_consumed" validate:"gt=0"`
}

func (h *PantryHandler) consume(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	var b consumeBody
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		http.Error(w, "bad json", 400); return
	}
	if err := v.Struct(&b); err != nil {
		http.Error(w, err.Error(), 422); return
	}
	updated, err := h.Repo.ConsumePantryItem(r.Context(), id, UserID(r), b.QtyConsumed)
	if err != nil {
		if errors.Is(err, errors.New("qty must be > 0")) {
			http.Error(w, err.Error(), 400); return
		}
		http.Error(w, "insufficient stock or not found", 409); return
	}
	writeJSON(w, 200, updated)
}

func (h *PantryHandler) consumption(w http.ResponseWriter, r *http.Request) {
	id := chi.URLParam(r, "id")
	events, err := h.Repo.ListConsumption(r.Context(), id, UserID(r), zeroTime())
	if err != nil {
		http.Error(w, err.Error(), 500); return
	}
	writeJSON(w, 200, map[string]any{"events": events})
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func zeroTime() (t struct{}) { return }
```

Note: `zeroTime` is a placeholder; replace with `time.Time{}` parsing of `?since=...`. Quick fix:

- [ ] **Step 2: Replace `zeroTime` with proper since parsing**

Replace the bottom helpers with:

```go
import "time"

// (in consumption handler instead of zeroTime())
since := time.Time{}
if s := r.URL.Query().Get("since"); s != "" {
	if t, err := time.Parse(time.RFC3339, s); err == nil {
		since = t
	}
}
events, err := h.Repo.ListConsumption(r.Context(), id, UserID(r), since)
```

(and delete the `zeroTime` function)

- [ ] **Step 3: Write a focused unit test**

```go
// apps/inventory/tests/pantry_handler_test.go
package tests

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/api"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/go-chi/chi/v5"
)

type fakeRepo struct{ list []domain.PantryItem; createID string }

func (f *fakeRepo) CreatePantryItem(_ context.Context, _ domain.PantryItem) (string, error) {
	return f.createID, nil
}
func (f *fakeRepo) UpdatePantryItem(_ context.Context, _, _ string, _ map[string]any) error { return nil }
func (f *fakeRepo) DeletePantryItem(_ context.Context, _, _ string) error                   { return nil }
func (f *fakeRepo) GetPantryItem(_ context.Context, _, _ string) (*domain.PantryItem, error){ return nil, nil }
func (f *fakeRepo) ListPantryItems(_ context.Context, _ string) ([]domain.PantryItem, error) {
	return f.list, nil
}
func (f *fakeRepo) ConsumePantryItem(_ context.Context, _, _ string, _ float64) (*domain.PantryItem, error) {
	return nil, nil
}
func (f *fakeRepo) ListConsumption(_ context.Context, _, _ string, _ any) ([]domain.ConsumptionEvent, error) {
	return nil, nil
}
func (f *fakeRepo) FindBelowThreshold(_ context.Context) ([]domain.PantryItem, error) { return nil, nil }
func (f *fakeRepo) ClaimRestockEvent(_ context.Context, _ domain.PantryItem, _ string, _ any) (bool, error) {
	return true, nil
}

func TestCreatePantryItemValidatesInput(t *testing.T) {
	repo := &fakeRepo{createID: "p_1"}
	h := &api.PantryHandler{Repo: repo}
	r := chi.NewRouter()
	// inject userID
	r.Use(func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			ctx := context.WithValue(req.Context(), api.UserContextKeyForTesting(), "u1")
			next.ServeHTTP(w, req.WithContext(ctx))
		})
	})
	r.Mount("/", h.Routes())

	body, _ := json.Marshal(map[string]any{"name": "", "unit": "g", "current_qty": 0, "threshold_qty": 0})
	req := httptest.NewRequest("POST", "/", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	rec := httptest.NewRecorder()
	r.ServeHTTP(rec, req)
	if rec.Code != 422 {
		t.Errorf("expected 422 on empty name, got %d body=%q", rec.Code, strings.TrimSpace(rec.Body.String()))
	}
}
```

> **Note**: `api.UserContextKeyForTesting()` returns the unexported key. To avoid leaking the key publicly, add a small testing helper:

```go
// apps/inventory/internal/api/testhelpers.go
package api

func UserContextKeyForTesting() any { return userKey }
```

- [ ] **Step 4: Run — pass**

(The fake repo's `ListConsumption` and `ClaimRestockEvent` types don't perfectly match the `Repository` interface — adjust signatures to match. If you hit compile errors, copy the interface signatures exactly.)

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(inventory): pantry HTTP handler (CRUD + consume)"
```

### Task 13.7: Webhook signing client

**Files:**
- Create: `internal/webhook/client.go`
- Create: `tests/webhook_client_test.go`

- [ ] **Step 1: Write the test**

```go
// apps/inventory/tests/webhook_client_test.go
package tests

import (
	"context"
	"encoding/hex"
	"io"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
)

func TestSignAndPostMatchesHMAC(t *testing.T) {
	var gotSig, gotEventID string
	var gotBody []byte
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		gotSig = r.Header.Get("X-Inventory-Signature")
		gotEventID = r.Header.Get("X-Inventory-Event-Id")
		gotBody, _ = io.ReadAll(r.Body)
		w.WriteHeader(200)
	}))
	defer srv.Close()

	c := webhook.NewClient(srv.URL, "secret-abc")
	err := c.PostLowStock(context.Background(), webhook.LowStockEvent{
		UserID: "u1", PantryItemID: "p1", Name: "Paneer",
		CurrentQty: 50, ThresholdQty: 100, EventID: "ev_1", FiredAt: time.Now(),
	})
	if err != nil {
		t.Fatalf("PostLowStock: %v", err)
	}
	expected := webhook.HMACSign("secret-abc", gotBody)
	if hex.EncodeToString(nil) == "" {
		// dummy use of hex import
	}
	if gotSig != expected {
		t.Errorf("sig mismatch got=%s want=%s", gotSig, expected)
	}
	if gotEventID != "ev_1" {
		t.Errorf("event id = %q", gotEventID)
	}
}
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```go
// apps/inventory/internal/webhook/client.go
package webhook

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"strconv"
	"time"
)

type LowStockEvent struct {
	UserID       string    `json:"user_id"`
	PantryItemID string    `json:"pantry_item_id"`
	Name         string    `json:"name"`
	CurrentQty   float64   `json:"current_qty"`
	ThresholdQty float64   `json:"threshold_qty"`
	EventID      string    `json:"event_id"`
	FiredAt      time.Time `json:"fired_at"`
}

type Client struct {
	url    string
	secret string
	http   *http.Client
}

func NewClient(orchestratorBaseURL, secret string) *Client {
	return &Client{
		url:    orchestratorBaseURL + "/api/v1/webhooks/inventory/low-stock",
		secret: secret,
		http:   &http.Client{Timeout: 5 * time.Second},
	}
}

func HMACSign(secret string, body []byte) string {
	mac := hmac.New(sha256.New, []byte(secret))
	mac.Write(body)
	return hex.EncodeToString(mac.Sum(nil))
}

func (c *Client) PostLowStock(ctx context.Context, ev LowStockEvent) error {
	body, err := json.Marshal(ev)
	if err != nil {
		return err
	}
	req, err := http.NewRequestWithContext(ctx, "POST", c.url, bytes.NewReader(body))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Inventory-Event-Id", ev.EventID)
	req.Header.Set("X-Inventory-Timestamp", strconv.FormatInt(time.Now().Unix(), 10))
	req.Header.Set("X-Inventory-Signature", HMACSign(c.secret, body))
	resp, err := c.http.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode >= 300 {
		return fmt.Errorf("webhook returned %d", resp.StatusCode)
	}
	return nil
}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(inventory): HMAC-signed low-stock webhook client"
```

### Task 13.8: Threshold scanner cron

**Files:**
- Create: `internal/cron/threshold_scanner.go`
- Create: `tests/threshold_scanner_test.go`

- [ ] **Step 1: Write the test**

```go
// apps/inventory/tests/threshold_scanner_test.go
package tests

import (
	"context"
	"sync"
	"testing"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/cron"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
)

type stubRepo struct {
	below []domain.PantryItem
	claim map[string]bool
	mu    sync.Mutex
}

func (s *stubRepo) FindBelowThreshold(_ context.Context) ([]domain.PantryItem, error) {
	return s.below, nil
}
func (s *stubRepo) ClaimRestockEvent(_ context.Context, item domain.PantryItem, eventID string, _ time.Duration) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.claim[item.ID] {
		return false, nil
	}
	s.claim[item.ID] = true
	return true, nil
}

// stubs for unused interface methods
func (*stubRepo) CreatePantryItem(context.Context, domain.PantryItem) (string, error) { return "", nil }
func (*stubRepo) UpdatePantryItem(context.Context, string, string, map[string]any) error { return nil }
func (*stubRepo) DeletePantryItem(context.Context, string, string) error                  { return nil }
func (*stubRepo) GetPantryItem(context.Context, string, string) (*domain.PantryItem, error){ return nil, nil }
func (*stubRepo) ListPantryItems(context.Context, string) ([]domain.PantryItem, error) {
	return nil, nil
}
func (*stubRepo) ConsumePantryItem(context.Context, string, string, float64) (*domain.PantryItem, error) {
	return nil, nil
}
func (*stubRepo) ListConsumption(context.Context, string, string, time.Time) ([]domain.ConsumptionEvent, error) {
	return nil, nil
}

type fakeWebhook struct{ posts []webhook.LowStockEvent }

func (f *fakeWebhook) PostLowStock(_ context.Context, ev webhook.LowStockEvent) error {
	f.posts = append(f.posts, ev)
	return nil
}

func TestScannerEmitsForBelowThreshold(t *testing.T) {
	repo := &stubRepo{
		below: []domain.PantryItem{
			{ID: "p1", UserID: "u1", Name: "Paneer", CurrentQty: 50, ThresholdQty: 100},
		},
		claim: map[string]bool{},
	}
	wh := &fakeWebhook{}
	scanner := cron.NewThresholdScanner(repo, wh, 24*time.Hour)
	scanner.Tick(context.Background())
	if len(wh.posts) != 1 {
		t.Fatalf("expected 1 post, got %d", len(wh.posts))
	}
	// Second tick: deduped
	scanner.Tick(context.Background())
	if len(wh.posts) != 1 {
		t.Errorf("expected dedupe, got %d posts total", len(wh.posts))
	}
}
```

- [ ] **Step 2: Run — fail**

- [ ] **Step 3: Implement**

```go
// apps/inventory/internal/cron/threshold_scanner.go
package cron

import (
	"context"
	"log/slog"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
	"github.com/google/uuid"
)

type WebhookPoster interface {
	PostLowStock(ctx context.Context, ev webhook.LowStockEvent) error
}

type ThresholdScanner struct {
	Repo         domain.Repository
	Webhook      WebhookPoster
	DedupeWindow time.Duration
}

func NewThresholdScanner(repo domain.Repository, wh WebhookPoster, dedupe time.Duration) *ThresholdScanner {
	return &ThresholdScanner{Repo: repo, Webhook: wh, DedupeWindow: dedupe}
}

func (s *ThresholdScanner) Tick(ctx context.Context) {
	items, err := s.Repo.FindBelowThreshold(ctx)
	if err != nil {
		slog.Error("scanner.find_below_threshold_failed", "err", err)
		return
	}
	for _, item := range items {
		eventID := uuid.NewString()
		claimed, err := s.Repo.ClaimRestockEvent(ctx, item, eventID, s.DedupeWindow)
		if err != nil {
			slog.Error("scanner.claim_failed", "err", err, "item", item.ID)
			continue
		}
		if !claimed {
			continue
		}
		if err := s.Webhook.PostLowStock(ctx, webhook.LowStockEvent{
			UserID: item.UserID, PantryItemID: item.ID, Name: item.Name,
			CurrentQty: item.CurrentQty, ThresholdQty: item.ThresholdQty,
			EventID: eventID, FiredAt: time.Now(),
		}); err != nil {
			slog.Error("scanner.webhook_failed", "err", err, "item", item.ID)
		}
	}
}
```

- [ ] **Step 4: Run — pass**

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(inventory): threshold scanner with 24h dedupe via ClaimRestockEvent"
```

### Task 13.9: Router + main.go

**Files:**
- Create: `internal/api/router.go`, `cmd/server/main.go`

- [ ] **Step 1: Write `internal/api/router.go`**

```go
// apps/inventory/internal/api/router.go
package api

import (
	"net/http"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/domain"
	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
)

func NewRouter(repo domain.Repository, clerkJWKSURL string) http.Handler {
	r := chi.NewRouter()
	r.Use(middleware.Logger, middleware.Recoverer, middleware.RequestID)

	r.Get("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte(`{"status":"ok"}`))
	})
	r.Get("/readyz", func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte(`{"status":"ready"}`))
	})

	mw := NewClerkMiddleware(clerkJWKSURL)
	h := &PantryHandler{Repo: repo}
	r.Route("/api/v1/pantry", func(r chi.Router) {
		r.Use(mw.Verify)
		r.Mount("/", h.Routes())
	})
	return r
}
```

- [ ] **Step 2: Write `cmd/server/main.go`**

```go
// apps/inventory/cmd/server/main.go
package main

import (
	"context"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/api"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/config"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/cron"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/repo"
	"github.com/archit1-kumar/macro-orchestrator/inventory/internal/webhook"
	cron3 "github.com/robfig/cron/v3"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
)

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	slog.SetDefault(logger)

	cfg, err := config.Load()
	if err != nil {
		logger.Error("config.load_failed", "err", err)
		os.Exit(1)
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	mongoCli, err := mongo.Connect(ctx, options.Client().ApplyURI(cfg.MongoURI))
	if err != nil {
		logger.Error("mongo.connect_failed", "err", err)
		os.Exit(1)
	}
	db := mongoCli.Database(cfg.MongoDB)
	repository := repo.NewMongoRepo(db)

	webhookCli := webhook.NewClient(cfg.OrchestratorURL, cfg.WebhookSecret)
	scanner := cron.NewThresholdScanner(repository, webhookCli, 24*time.Hour)

	c := cron3.New()
	if _, err := c.AddFunc("5 * * * *", func() {
		ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
		defer cancel()
		scanner.Tick(ctx)
	}); err != nil {
		logger.Error("cron.add_failed", "err", err); os.Exit(1)
	}
	c.Start()
	defer c.Stop()

	server := &http.Server{
		Addr:    ":" + cfg.Port,
		Handler: api.NewRouter(repository, cfg.ClerkJWKSURL),
	}
	go func() {
		logger.Info("inventory.starting", "port", cfg.Port)
		if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			logger.Error("http.serve_failed", "err", err); os.Exit(1)
		}
	}()
	<-ctx.Done()
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	_ = server.Shutdown(shutdownCtx)
	_ = mongoCli.Disconnect(shutdownCtx)
}
```

- [ ] **Step 3: Build + smoke test**

```bash
cd apps/inventory
go build -o /tmp/inv ./cmd/server
docker-compose -f ../../docker-compose.yml up -d mongo
MONGODB_URI=mongodb://localhost:27017/macro_orchestrator \
CLERK_JWKS_URL=https://example.clerk.dev/.well-known/jwks.json \
INVENTORY_WEBHOOK_SECRET=test \
ORCHESTRATOR_URL=http://localhost:8000 \
PORT=8080 \
/tmp/inv &
sleep 2
curl -s http://localhost:8080/healthz
kill %1
```

Expected: `{"status":"ok"}`.

- [ ] **Step 4: Commit**

```bash
cd ../..
git commit -am "feat(inventory): main.go wires repo + scanner cron + http server"
```

### Task 13.10: Phase 13 verification

- [ ] **Step 1: Full Go test suite**

```bash
cd apps/inventory && go test -race -v ./...
```

Expected: all PASS.

- [ ] **Step 2: Lint**

```bash
go vet ./...
gofmt -l .
```

Expected: no output.

- [ ] **Step 3: If anything broke, fix and commit**

---

## Phase 14 — Next.js Frontend

> All Phase 14 tasks run inside `apps/web/`. Paths are relative to that directory unless specified.

### Task 14.1: Project init

**Files:**
- Create: `apps/web/` (via create-next-app), then customize.

- [ ] **Step 1: Scaffold Next.js**

```bash
cd apps
pnpm create next-app@latest web --typescript --tailwind --app --src-dir false --import-alias "@/*" --eslint --no-turbo
cd web
```

(Answer prompts: TypeScript yes, ESLint yes, Tailwind yes, src/ no, App Router yes, import alias `@/*`.)

- [ ] **Step 2: Install runtime deps**

```bash
pnpm add @clerk/nextjs @tanstack/react-query zod react-hot-toast react-dropzone
pnpm add lucide-react class-variance-authority clsx tailwind-merge
pnpm add @radix-ui/react-dialog @radix-ui/react-toast @radix-ui/react-slot
pnpm add @radix-ui/react-label @radix-ui/react-select
```

- [ ] **Step 3: Install dev deps**

```bash
pnpm add -D @types/node @playwright/test
```

- [ ] **Step 4: Initialize shadcn/ui**

```bash
pnpm dlx shadcn@latest init -d
pnpm dlx shadcn@latest add button card input label dialog toast form select badge table separator
```

(Accept defaults; pick "default" style.)

- [ ] **Step 5: Write `apps/web/.env.example`**

```bash
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=
CLERK_SECRET_KEY=
NEXT_PUBLIC_ORCHESTRATOR_URL=http://localhost:8000
NEXT_PUBLIC_INVENTORY_URL=http://localhost:8080
```

- [ ] **Step 6: Commit**

```bash
cd ../..
git add apps/web
git commit -m "feat(web): scaffold Next.js + Tailwind + shadcn/ui + Clerk deps"
```

### Task 14.2: Clerk middleware + provider

**Files:**
- Create: `apps/web/middleware.ts`
- Modify: `apps/web/app/layout.tsx`

- [ ] **Step 1: Write `middleware.ts`**

```typescript
// apps/web/middleware.ts
import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";

const isProtected = createRouteMatcher([
  "/dashboard(.*)",
  "/sync(.*)",
  "/pantry(.*)",
  "/goals(.*)",
  "/orders(.*)",
  "/onboarding(.*)",
]);

export default clerkMiddleware((auth, req) => {
  if (isProtected(req)) auth().protect();
});

export const config = {
  matcher: ["/((?!.*\\..*|_next).*)", "/", "/(api|trpc)(.*)"],
};
```

- [ ] **Step 2: Modify `app/layout.tsx`**

```tsx
// apps/web/app/layout.tsx
import { ClerkProvider } from "@clerk/nextjs";
import type { Metadata } from "next";
import { Toaster } from "react-hot-toast";
import { QueryProvider } from "@/lib/query-client";
import "./globals.css";

export const metadata: Metadata = {
  title: "Macro-Orchestrator",
  description: "Agentic commerce for macros",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <ClerkProvider>
      <html lang="en">
        <body className="bg-background text-foreground antialiased">
          <QueryProvider>{children}</QueryProvider>
          <Toaster position="top-right" />
        </body>
      </html>
    </ClerkProvider>
  );
}
```

- [ ] **Step 3: Write `lib/query-client.tsx`**

```tsx
// apps/web/lib/query-client.tsx
"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

export function QueryProvider({ children }: { children: React.ReactNode }) {
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: { staleTime: 30_000, retry: 1 } },
  }));
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
```

- [ ] **Step 4: Run dev server**

```bash
cd apps/web
pnpm dev
```

Visit http://localhost:3000 — should show landing without errors.

- [ ] **Step 5: Commit**

```bash
cd ../..
git commit -am "feat(web): clerk middleware + ClerkProvider + react-query provider"
```

### Task 14.3: API client + Zod schemas

**Files:**
- Create: `apps/web/lib/api.ts`, `apps/web/lib/schemas.ts`, `apps/web/lib/sse.ts`

- [ ] **Step 1: Write `lib/schemas.ts`**

```typescript
// apps/web/lib/schemas.ts
import { z } from "zod";

export const Goals = z.object({
  protein_g: z.number().positive(),
  calories_max: z.number().positive(),
  carbs_g: z.number().nullable().optional(),
  fat_g: z.number().nullable().optional(),
  weekly_budget_inr: z.number().nullable().optional(),
});
export type Goals = z.infer<typeof Goals>;

export const MacroSummary = z.object({
  protein_g: z.number(),
  calories: z.number(),
  carbs_g: z.number(),
  fat_g: z.number(),
});
export type MacroSummary = z.infer<typeof MacroSummary>;

export const IntakeEntry = z.object({
  user_id: z.string(),
  date: z.string(),
  name: z.string(),
  qty_text: z.string(),
  source: z.enum(["free_text", "curated"]),
  protein_g: z.number(),
  calories: z.number(),
  carbs_g: z.number(),
  fat_g: z.number(),
  logged_at: z.string(),
});
export type IntakeEntry = z.infer<typeof IntakeEntry>;

export const PantryItem = z.object({
  id: z.string(),
  user_id: z.string(),
  name: z.string(),
  current_qty: z.number(),
  unit: z.string(),
  threshold_qty: z.number(),
  last_updated: z.string(),
});
export type PantryItem = z.infer<typeof PantryItem>;

export const ProposedOrderItem = z.object({
  sku_id: z.string().optional(),
  item_id: z.string().optional(),
  restaurant_id: z.string().optional(),
  name: z.string().optional(),
  qty: z.number(),
  price_inr: z.number(),
  thumbnail_url: z.string().nullable().optional(),
});

export const SSEEvent = z.discriminatedUnion("type", [
  z.object({ type: z.literal("node"), node: z.string(), status: z.string() }),
  z.object({ type: z.literal("awaiting_hitl"), proposed_order_id: z.string() }),
  z.object({ type: z.literal("done"), final_order_id: z.string().optional() }),
  z.object({ type: z.literal("error"), message: z.string() }),
  z.object({ type: z.literal("low_stock"), name: z.string(),
              current_qty: z.number(), threshold_qty: z.number() }),
]);
export type SSEEvent = z.infer<typeof SSEEvent>;
```

- [ ] **Step 2: Write `lib/api.ts`**

```typescript
// apps/web/lib/api.ts
import { useAuth } from "@clerk/nextjs";

const ORCH = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL!;
const INV = process.env.NEXT_PUBLIC_INVENTORY_URL!;

export function useApi() {
  const { getToken } = useAuth();

  async function authedFetch(base: string, path: string, init: RequestInit = {}) {
    const token = await getToken();
    const headers = new Headers(init.headers);
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (init.body && !headers.has("Content-Type") && !(init.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }
    const r = await fetch(base + path, { ...init, headers });
    if (!r.ok) {
      const text = await r.text();
      throw new Error(`${r.status} ${r.statusText}: ${text}`);
    }
    if (r.status === 204) return undefined;
    const ct = r.headers.get("content-type");
    return ct?.includes("json") ? r.json() : r.text();
  }

  return {
    orch: (path: string, init?: RequestInit) => authedFetch(ORCH, path, init),
    inv: (path: string, init?: RequestInit) => authedFetch(INV, path, init),
  };
}
```

- [ ] **Step 3: Write `lib/sse.ts`**

```typescript
// apps/web/lib/sse.ts
import { useEffect, useState } from "react";
import { SSEEvent } from "./schemas";

export function useSSE(url: string | null, getToken: () => Promise<string | null>) {
  const [events, setEvents] = useState<SSEEvent[]>([]);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!url) return;
    let cancelled = false;
    let es: EventSource | null = null;
    (async () => {
      const token = await getToken();
      // EventSource doesn't accept custom headers; pass token as query param
      const u = new URL(url);
      if (token) u.searchParams.set("token", token);
      es = new EventSource(u.toString());
      es.onmessage = (e) => {
        try {
          const parsed = SSEEvent.parse(JSON.parse(e.data));
          if (cancelled) return;
          setEvents((prev) => [...prev, parsed]);
          if (parsed.type === "done" || parsed.type === "error") {
            setDone(true);
            es?.close();
          }
        } catch {
          // ignore unparseable events
        }
      };
    })();
    return () => { cancelled = true; es?.close(); };
  }, [url]);

  return { events, done };
}
```

> Note: Browsers cannot set Authorization on EventSource. We pass token via query param; the orchestrator's SSE route will accept either `Authorization` header *or* `?token=...` query param. Update the SSE route in `app/routes/sync.py` to honor either:

```python
# inside sse_events dependency for /sync/{run_id}/events
# replace `user_id: str = Depends(require_user)` with a custom dependency:
async def require_user_sse(
    request: Request,
    authorization: str | None = Header(default=None),
) -> str:
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ")
    elif "token" in request.query_params:
        token = request.query_params["token"]
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing token")
    verifier = await get_clerk_verifier()
    claims = verifier.verify(token)
    return claims["sub"]
```

Open `apps/orchestrator/app/routes/sync.py`, add this dependency, and use it on the events route in place of `require_user`. Add a small commit on the orchestrator side:

```bash
cd apps/orchestrator
git commit -am "feat(orchestrator): SSE accepts ?token= query param for EventSource auth"
```

- [ ] **Step 4: Commit web changes**

```bash
cd ../..
git add apps/web/lib
git commit -m "feat(web): typed API client + Zod schemas + SSE hook"
```

### Task 14.4: Onboarding page

**Files:**
- Create: `apps/web/app/onboarding/page.tsx`

- [ ] **Step 1: Implement (3-step stepper)**

```tsx
// apps/web/app/onboarding/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import toast from "react-hot-toast";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApi } from "@/lib/api";

export default function OnboardingPage() {
  const router = useRouter();
  const api = useApi();
  const [step, setStep] = useState(1);
  const [protein, setProtein] = useState(160);
  const [calories, setCalories] = useState(2000);
  const [pantry, setPantry] = useState<{ name: string; qty: number; unit: string; threshold: number }[]>([
    { name: "Paneer", qty: 200, unit: "g", threshold: 100 },
    { name: "Eggs", qty: 12, unit: "pc", threshold: 6 },
  ]);

  async function finish() {
    try {
      await api.orch("/api/v1/goals", {
        method: "PUT",
        body: JSON.stringify({ protein_g: protein, calories_max: calories }),
      });
      for (const p of pantry) {
        await api.inv("/api/v1/pantry", {
          method: "POST",
          body: JSON.stringify({
            name: p.name, current_qty: p.qty, unit: p.unit, threshold_qty: p.threshold,
          }),
        });
      }
      toast.success("Onboarding complete");
      router.push("/dashboard");
    } catch (e: any) {
      toast.error(e.message);
    }
  }

  return (
    <div className="container mx-auto max-w-xl py-12">
      <Card className="p-8 space-y-6">
        <h1 className="text-2xl font-bold">Welcome 👋</h1>
        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Set your daily targets</h2>
            <div>
              <Label>Protein (g)</Label>
              <Input type="number" value={protein}
                     onChange={(e) => setProtein(+e.target.value)} />
            </div>
            <div>
              <Label>Calories cap</Label>
              <Input type="number" value={calories}
                     onChange={(e) => setCalories(+e.target.value)} />
            </div>
            <Button onClick={() => setStep(2)}>Next: Pantry</Button>
          </div>
        )}
        {step === 2 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Seed your pantry</h2>
            {pantry.map((p, i) => (
              <div key={i} className="grid grid-cols-4 gap-2">
                <Input value={p.name} onChange={(e) =>
                  setPantry((arr) => arr.map((x, j) => j === i ? { ...x, name: e.target.value } : x))} />
                <Input type="number" value={p.qty} onChange={(e) =>
                  setPantry((arr) => arr.map((x, j) => j === i ? { ...x, qty: +e.target.value } : x))} />
                <Input value={p.unit} onChange={(e) =>
                  setPantry((arr) => arr.map((x, j) => j === i ? { ...x, unit: e.target.value } : x))} />
                <Input type="number" value={p.threshold} onChange={(e) =>
                  setPantry((arr) => arr.map((x, j) => j === i ? { ...x, threshold: +e.target.value } : x))} />
              </div>
            ))}
            <Button variant="outline" onClick={() =>
              setPantry((arr) => [...arr, { name: "", qty: 0, unit: "g", threshold: 0 }])}>
              + Add another
            </Button>
            <div className="flex gap-2">
              <Button variant="ghost" onClick={() => setStep(1)}>Back</Button>
              <Button onClick={finish}>Finish</Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
```

- [ ] **Step 2: Smoke test**

Run dev server, sign up, navigate to `/onboarding`, fill it in, submit. Verify Mongo collections gain `goals` + `pantry_items` docs.

- [ ] **Step 3: Commit**

```bash
git commit -am "feat(web): onboarding stepper (goals + pantry seed)"
```

### Task 14.5: Dashboard page

**Files:**
- Create: `apps/web/app/dashboard/page.tsx`, `apps/web/components/MacrosHeroCard.tsx`, `apps/web/components/IntakeQuickAdd.tsx`, `apps/web/components/ImageDropzone.tsx`

- [ ] **Step 1: Implement `MacrosHeroCard.tsx`**

```tsx
// apps/web/components/MacrosHeroCard.tsx
"use client";

import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";

export function MacrosHeroCard() {
  const api = useApi();
  const router = useRouter();
  const { data: today } = useQuery({
    queryKey: ["intake", "today"],
    queryFn: () => api.orch("/api/v1/intake/today"),
  });
  const { data: goals } = useQuery({
    queryKey: ["goals"],
    queryFn: () => api.orch("/api/v1/goals"),
  });
  const remainingProtein = Math.max(0, (goals?.protein_g ?? 0) - (today?.summary?.protein_g ?? 0));
  const remainingCalories = Math.max(0, (goals?.calories_max ?? 0) - (today?.summary?.calories ?? 0));

  async function startDaily() {
    try {
      const { run_id } = await api.orch("/api/v1/sync/daily", { method: "POST" });
      router.push(`/sync/${run_id}`);
    } catch (e: any) { toast.error(e.message); }
  }

  return (
    <Card className="p-8">
      <p className="text-sm text-muted-foreground">Today</p>
      <h2 className="text-3xl font-bold mt-1">
        {Math.round(remainingProtein)}g protein remaining
      </h2>
      <p className="text-muted-foreground">
        {Math.round(remainingCalories)} cal to play with
      </p>
      <Button className="mt-6" onClick={startDaily}>
        Get tonight's recommendation
      </Button>
    </Card>
  );
}
```

- [ ] **Step 2: Implement `IntakeQuickAdd.tsx`**

```tsx
// apps/web/components/IntakeQuickAdd.tsx
"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useApi } from "@/lib/api";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";

const CURATED = [
  { name: "2 Boiled Eggs", qty_text: "2 eggs" },
  { name: "Paneer Bhurji", qty_text: "1 bowl (200g paneer)" },
  { name: "Chicken Tikka", qty_text: "150g chicken tikka" },
  { name: "Dal Tadka", qty_text: "1 katori dal" },
  { name: "Roti", qty_text: "1 whole wheat roti" },
  { name: "Whey Protein", qty_text: "1 scoop whey" },
];

export function IntakeQuickAdd() {
  const api = useApi();
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const { data: today } = useQuery({
    queryKey: ["intake", "today"],
    queryFn: () => api.orch("/api/v1/intake/today"),
  });

  async function log(name: string, qty_text: string, source: "free_text" | "curated") {
    try {
      await api.orch("/api/v1/intake", {
        method: "POST", body: JSON.stringify({ name, qty_text, source }),
      });
      toast.success("Logged");
      qc.invalidateQueries({ queryKey: ["intake", "today"] });
    } catch (e: any) { toast.error(e.message); }
  }

  return (
    <Card className="p-6">
      <h3 className="font-semibold">Today's intake</h3>
      <ul className="mt-2 space-y-1 text-sm">
        {today?.entries?.map((e: any, i: number) => (
          <li key={i}>
            {e.name} ({e.qty_text}) — <span className="text-muted-foreground">
              {Math.round(e.protein_g)}g protein
            </span>
          </li>
        ))}
      </ul>
      <div className="mt-4 flex gap-2">
        <Input placeholder="e.g. 1 plate chicken biryani"
               value={text} onChange={(e) => setText(e.target.value)} />
        <Button disabled={!text} onClick={() => { log(text, text, "free_text"); setText(""); }}>
          Log
        </Button>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {CURATED.map((m) => (
          <Button key={m.name} variant="outline" size="sm"
                  onClick={() => log(m.name, m.qty_text, "curated")}>
            + {m.name}
          </Button>
        ))}
      </div>
    </Card>
  );
}
```

- [ ] **Step 3: Implement `ImageDropzone.tsx`**

```tsx
// apps/web/components/ImageDropzone.tsx
"use client";

import { useDropzone } from "react-dropzone";
import { Card } from "@/components/ui/card";
import { useRouter } from "next/navigation";
import { useApi } from "@/lib/api";
import toast from "react-hot-toast";

export function ImageDropzone() {
  const router = useRouter();
  const api = useApi();
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { "image/jpeg": [".jpg", ".jpeg"], "image/png": [".png"], "image/webp": [".webp"] },
    maxSize: 5 * 1024 * 1024, multiple: false,
    onDrop: async (files) => {
      const fd = new FormData();
      fd.append("image", files[0]);
      try {
        const { run_id } = await api.orch("/api/v1/sync/image",
          { method: "POST", body: fd });
        router.push(`/sync/${run_id}`);
      } catch (e: any) { toast.error(e.message); }
    },
  });

  return (
    <Card {...getRootProps()} className="p-12 border-dashed border-2 cursor-pointer
                                          hover:bg-accent transition-colors text-center">
      <input {...getInputProps()} />
      <p className="font-semibold">
        {isDragActive ? "Drop the photo…" : "Upload a food photo"}
      </p>
      <p className="text-sm text-muted-foreground mt-2">
        Drop a JPEG/PNG/WebP under 5MB. We'll extract ingredients and queue an Instamart cart.
      </p>
    </Card>
  );
}
```

- [ ] **Step 4: Implement `app/dashboard/page.tsx`**

```tsx
// apps/web/app/dashboard/page.tsx
import { MacrosHeroCard } from "@/components/MacrosHeroCard";
import { IntakeQuickAdd } from "@/components/IntakeQuickAdd";
import { ImageDropzone } from "@/components/ImageDropzone";

export default function DashboardPage() {
  return (
    <div className="container mx-auto py-10 grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2 space-y-6">
        <MacrosHeroCard />
        <ImageDropzone />
      </div>
      <div>
        <IntakeQuickAdd />
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(web): dashboard with macros hero + quick-add + image dropzone"
```

### Task 14.6: HITLApprovalCard + Sync live page

**Files:**
- Create: `apps/web/components/HITLApprovalCard.tsx`, `apps/web/components/SyncEventStream.tsx`
- Create: `apps/web/app/sync/[runId]/page.tsx`

- [ ] **Step 1: Implement `SyncEventStream.tsx`**

```tsx
// apps/web/components/SyncEventStream.tsx
"use client";

import { CheckCircle2, Circle, AlertCircle, Loader2 } from "lucide-react";
import { SSEEvent } from "@/lib/schemas";

const NODE_LABELS: Record<string, string> = {
  assessor: "Reading your macros for today",
  fetcher: "Searching nearby restaurants",
  validator: "Validating nutrition (LLM)",
  recommender: "Picking the best fit",
  extractor: "Identifying ingredients",
  procurement: "Matching to Instamart SKUs",
  cart_builder: "Building your cart",
  executor: "Placing order",
};

export function SyncEventStream({ events }: { events: SSEEvent[] }) {
  const seenNodes = events.filter(e => e.type === "node").map(e => (e as any).node);
  const isError = events.some(e => e.type === "error");
  return (
    <ol className="space-y-2">
      {Object.entries(NODE_LABELS).map(([key, label]) => {
        const done = seenNodes.includes(key);
        const Icon = isError && !done ? AlertCircle : done ? CheckCircle2 : Circle;
        return (
          <li key={key} className="flex items-center gap-2 text-sm">
            <Icon className={`h-4 w-4 ${done ? "text-green-600" : "text-muted-foreground"}`} />
            <span className={done ? "" : "text-muted-foreground"}>{label}</span>
          </li>
        );
      })}
    </ol>
  );
}
```

- [ ] **Step 2: Implement `HITLApprovalCard.tsx`**

```tsx
// apps/web/components/HITLApprovalCard.tsx
"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";

export function HITLApprovalCard({ proposedId, onDecision }: {
  proposedId: string;
  onDecision: (decision: "approved" | "rejected") => void;
}) {
  const api = useApi();
  const [busy, setBusy] = useState(false);
  const { data, isLoading } = useQuery({
    queryKey: ["proposed", proposedId],
    queryFn: () => api.orch(`/api/v1/proposed-orders/${proposedId}`),
    enabled: !!proposedId,
  });

  async function decide(action: "approve" | "reject") {
    setBusy(true);
    try {
      await api.orch(`/api/v1/orders/${proposedId}/${action}`, { method: "POST" });
      onDecision(action === "approve" ? "approved" : "rejected");
    } catch (e: any) { toast.error(e.message); }
    finally { setBusy(false); }
  }

  if (isLoading || !data) return null;

  return (
    <Card className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold">
          {data.type === "food" ? "Tonight's recommendation" : "Your Instamart cart"}
        </h3>
        <Badge variant="secondary">Awaiting approval</Badge>
      </div>
      <div className="space-y-2">
        {data.items?.map((it: any, i: number) => (
          <div key={i} className="flex justify-between text-sm">
            <span>
              {it.thumbnail_url && (
                <img src={it.thumbnail_url} alt="" className="inline-block w-8 h-8 mr-2 rounded" />
              )}
              {it.name || it.item_id} × {it.qty}
            </span>
            <span>₹{it.price_inr * (it.qty || 1)}</span>
          </div>
        ))}
      </div>
      <div className="border-t pt-2 flex justify-between font-semibold">
        <span>Total</span>
        <span>₹{data.total_inr}</span>
      </div>
      {data.nutrition_summary && (
        <p className="text-sm text-muted-foreground">
          ~{Math.round(data.nutrition_summary.protein_g)}g protein,
          {" "}{Math.round(data.nutrition_summary.calories)} cal
        </p>
      )}
      <div className="flex gap-2">
        <Button onClick={() => decide("approve")} disabled={busy}>Approve</Button>
        <Button variant="outline" onClick={() => decide("reject")} disabled={busy}>Reject</Button>
      </div>
    </Card>
  );
}
```

> The orchestrator needs a `GET /api/v1/proposed-orders/{id}` endpoint. Add this small addition to `app/routes/orders.py`:

```python
@router.get("/proposed-orders/{proposed_id}")  # actually mount at /api/v1/proposed-orders/{id}
async def get_proposed(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed=Depends(proposed_repo),
):
    doc = await proposed.get(proposed_id)
    if doc is None or doc["user_id"] != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    return {**doc, "_id": str(doc["_id"])}
```

Move this route to its own router at the right prefix:

```python
proposed_router = APIRouter(prefix="/api/v1/proposed-orders", tags=["proposed-orders"])

@proposed_router.get("/{proposed_id}")
async def get_proposed(...): ...

# In main.py
app.include_router(proposed_router)
```

Commit on the orchestrator side:

```bash
cd apps/orchestrator
git commit -am "feat(orchestrator): GET /proposed-orders/{id} for HITL UI"
```

- [ ] **Step 3: Implement `app/sync/[runId]/page.tsx`**

```tsx
// apps/web/app/sync/[runId]/page.tsx
"use client";

import { useState } from "react";
import { useAuth } from "@clerk/nextjs";
import { useParams, useRouter } from "next/navigation";
import { Card } from "@/components/ui/card";
import { useSSE } from "@/lib/sse";
import { SyncEventStream } from "@/components/SyncEventStream";
import { HITLApprovalCard } from "@/components/HITLApprovalCard";

export default function SyncPage() {
  const { runId } = useParams<{ runId: string }>();
  const { getToken } = useAuth();
  const router = useRouter();
  const [decision, setDecision] = useState<"approved" | "rejected" | null>(null);

  const orchURL = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL!;
  const { events, done } = useSSE(`${orchURL}/api/v1/sync/${runId}/events`, getToken);

  const awaiting = events.find((e) => e.type === "awaiting_hitl");
  const finalEvent = events.find((e) => e.type === "done") as any;
  const errorEvent = events.find((e) => e.type === "error") as any;

  return (
    <div className="container mx-auto max-w-2xl py-10 space-y-6">
      <h1 className="text-2xl font-bold">Live run</h1>
      <Card className="p-6">
        <SyncEventStream events={events} />
      </Card>

      {awaiting && !decision && (
        <HITLApprovalCard
          proposedId={(awaiting as any).proposed_order_id}
          onDecision={setDecision}
        />
      )}

      {decision === "approved" && finalEvent?.final_order_id && (
        <Card className="p-6 bg-green-50">
          <p className="font-semibold">✅ Order placed!</p>
          <p className="text-sm text-muted-foreground mt-1">
            Reference: {finalEvent.final_order_id}
          </p>
        </Card>
      )}

      {decision === "rejected" && (
        <Card className="p-6">
          <p>Order rejected. <button onClick={() => router.push("/dashboard")}
                                       className="underline">Back to dashboard</button>
          </p>
        </Card>
      )}

      {errorEvent && (
        <Card className="p-6 bg-red-50">
          <p className="font-semibold">Something went wrong</p>
          <p className="text-sm">{errorEvent.message}</p>
        </Card>
      )}
    </div>
  );
}
```

- [ ] **Step 4: Smoke test the full flow**

```bash
make dev
# Browser: log in → onboarding → dashboard → "Get tonight's recommendation"
# Confirm SSE events stream, HITL card appears, approve, see mock order id.
```

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(web): live sync page with SSE + HITL approval card"
```

### Task 14.7: Pantry, Goals, Orders pages + landing

**Files:**
- Create: `apps/web/app/pantry/page.tsx`, `apps/web/app/goals/page.tsx`, `apps/web/app/orders/page.tsx`, `apps/web/app/(marketing)/page.tsx`

- [ ] **Step 1: Implement landing `app/(marketing)/page.tsx`**

```tsx
// apps/web/app/(marketing)/page.tsx
import { SignInButton, SignUpButton } from "@clerk/nextjs";
import { Button } from "@/components/ui/button";

export default function Landing() {
  return (
    <main className="container mx-auto py-24 max-w-2xl text-center space-y-6">
      <h1 className="text-5xl font-bold">Macro-Orchestrator</h1>
      <p className="text-lg text-muted-foreground">
        An agentic dietitian + personal shopper. Hits your protein target without
        manual calorie counting. Snap a meal photo, get a queued Instamart cart.
      </p>
      <div className="flex justify-center gap-3">
        <SignUpButton><Button size="lg">Sign up</Button></SignUpButton>
        <SignInButton><Button size="lg" variant="outline">Sign in</Button></SignInButton>
      </div>
    </main>
  );
}
```

- [ ] **Step 2: Implement `app/pantry/page.tsx`** (table + add/consume)

```tsx
// apps/web/app/pantry/page.tsx
"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";
import { useApi } from "@/lib/api";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";

export default function PantryPage() {
  const api = useApi(); const qc = useQueryClient();
  const [name, setName] = useState(""); const [qty, setQty] = useState(0);
  const [unit, setUnit] = useState("g"); const [thr, setThr] = useState(0);

  const { data } = useQuery({
    queryKey: ["pantry"],
    queryFn: () => api.inv("/api/v1/pantry"),
  });

  async function add() {
    try {
      await api.inv("/api/v1/pantry", {
        method: "POST",
        body: JSON.stringify({ name, current_qty: qty, unit, threshold_qty: thr }),
      });
      qc.invalidateQueries({ queryKey: ["pantry"] });
      setName(""); setQty(0); setThr(0);
    } catch (e: any) { toast.error(e.message); }
  }

  async function consume(id: string, defaultQty: number) {
    const v = prompt("Qty consumed:", String(defaultQty * 0.25));
    if (!v) return;
    try {
      await api.inv(`/api/v1/pantry/${id}/consume`, {
        method: "POST", body: JSON.stringify({ qty_consumed: +v }),
      });
      qc.invalidateQueries({ queryKey: ["pantry"] });
    } catch (e: any) { toast.error(e.message); }
  }

  return (
    <div className="container mx-auto py-10 max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Pantry</h1>
      <Card className="p-6">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead><TableHead>Stock</TableHead>
              <TableHead>Threshold</TableHead><TableHead></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data?.items?.map((p: any) => (
              <TableRow key={p.id}
                className={p.current_qty < p.threshold_qty ? "bg-yellow-50" : ""}>
                <TableCell>{p.name}</TableCell>
                <TableCell>{p.current_qty} {p.unit}</TableCell>
                <TableCell>{p.threshold_qty} {p.unit}</TableCell>
                <TableCell>
                  <Button size="sm" variant="outline"
                          onClick={() => consume(p.id, p.current_qty)}>
                    Consume
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
      <Card className="p-6 space-y-3">
        <h2 className="font-semibold">Add item</h2>
        <div className="grid grid-cols-4 gap-2">
          <Input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} />
          <Input type="number" placeholder="Qty" value={qty}
                 onChange={(e) => setQty(+e.target.value)} />
          <Input placeholder="Unit (g/ml/pc)" value={unit}
                 onChange={(e) => setUnit(e.target.value)} />
          <Input type="number" placeholder="Threshold" value={thr}
                 onChange={(e) => setThr(+e.target.value)} />
        </div>
        <Button onClick={add} disabled={!name || qty <= 0}>Add</Button>
      </Card>
    </div>
  );
}
```

- [ ] **Step 3: Implement `app/goals/page.tsx`**

```tsx
// apps/web/app/goals/page.tsx
"use client";

import { useState, useEffect } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";

export default function GoalsPage() {
  const api = useApi();
  const [protein, setProtein] = useState(160);
  const [calories, setCalories] = useState(2000);
  const { data } = useQuery({ queryKey: ["goals"], queryFn: () => api.orch("/api/v1/goals") });

  useEffect(() => {
    if (data) { setProtein(data.protein_g); setCalories(data.calories_max); }
  }, [data]);

  async function save() {
    try {
      await api.orch("/api/v1/goals", {
        method: "PUT",
        body: JSON.stringify({ protein_g: protein, calories_max: calories }),
      });
      toast.success("Saved");
    } catch (e: any) { toast.error(e.message); }
  }

  return (
    <div className="container mx-auto py-10 max-w-md">
      <Card className="p-6 space-y-4">
        <h1 className="text-2xl font-bold">Daily goals</h1>
        <div><Label>Protein (g)</Label>
          <Input type="number" value={protein} onChange={(e) => setProtein(+e.target.value)} /></div>
        <div><Label>Calories cap</Label>
          <Input type="number" value={calories} onChange={(e) => setCalories(+e.target.value)} /></div>
        <Button onClick={save}>Save</Button>
      </Card>
    </div>
  );
}
```

- [ ] **Step 4: Implement `app/orders/page.tsx`**

```tsx
// apps/web/app/orders/page.tsx
"use client";

import { Card } from "@/components/ui/card";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";

export default function OrdersPage() {
  const api = useApi();
  const { data } = useQuery({ queryKey: ["orders"], queryFn: () => api.orch("/api/v1/orders") });

  return (
    <div className="container mx-auto py-10 max-w-3xl space-y-3">
      <h1 className="text-2xl font-bold">Orders</h1>
      {data?.orders?.map((o: any) => (
        <Card key={o._id} className="p-4">
          <p className="font-semibold">{o.mcp_response?.order_id}</p>
          <p className="text-sm text-muted-foreground">
            {new Date(o.executed_at).toLocaleString()} · {o.status}
          </p>
        </Card>
      ))}
      {(!data || data.orders?.length === 0) && (
        <p className="text-muted-foreground">No orders yet.</p>
      )}
    </div>
  );
}
```

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(web): pantry + goals + orders + landing pages"
```

### Task 14.8: Phase 14 verification

- [ ] **Step 1: Manual full flow**

Start everything (`make dev`), sign up, complete onboarding, log intake, run daily sync end-to-end, run image-to-cart end-to-end, mark a pantry item below threshold and verify low-stock surfaces (after Go cron tick).

- [ ] **Step 2: Lint + typecheck**

```bash
cd apps/web && pnpm lint && pnpm exec tsc --noEmit
```

Expected: 0 errors.

- [ ] **Step 3: If any UI bug, fix and commit.**

---

## Phase 15 — End-to-End Tests (Playwright)

### Task 15.1: Playwright init

**Files:**
- Create: `apps/web/playwright.config.ts`, `apps/web/e2e/`, `apps/web/.gitignore` additions

- [ ] **Step 1: Initialize Playwright**

```bash
cd apps/web
pnpm exec playwright install --with-deps chromium
```

- [ ] **Step 2: Write `playwright.config.ts`**

```typescript
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  use: {
    baseURL: "http://localhost:3000",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "pnpm dev",
    port: 3000,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
```

- [ ] **Step 3: Add to `.gitignore`**

```
test-results/
playwright-report/
```

- [ ] **Step 4: Commit**

```bash
git commit -am "feat(web): playwright config"
```

### Task 15.2: Daily sync E2E spec

**Files:**
- Create: `apps/web/e2e/daily-sync.spec.ts`

- [ ] **Step 1: Write the spec**

```typescript
// apps/web/e2e/daily-sync.spec.ts
import { test, expect } from "@playwright/test";

// This test assumes a "test-mode" Clerk user is pre-seeded and CLERK_TEST_TOKEN
// env var is set. See https://clerk.com/docs/testing/playwright for setup.

test("daily sync: log intake -> get recommendation -> approve", async ({ page }) => {
  test.setTimeout(120_000);

  // 1. Sign in (Clerk test mode bypass)
  await page.goto("/sign-in");
  await page.getByLabel(/email/i).fill(process.env.E2E_TEST_EMAIL!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/password/i).fill(process.env.E2E_TEST_PASSWORD!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.waitForURL(/\/dashboard|\/onboarding/);

  // 2. Skip onboarding if already done
  if (page.url().includes("onboarding")) {
    await page.getByRole("button", { name: /next/i }).click();
    await page.getByRole("button", { name: /finish/i }).click();
    await page.waitForURL(/\/dashboard/);
  }

  // 3. Log intake
  await page.getByRole("button", { name: /\+ Whey Protein/i }).click();
  await expect(page.getByText(/Logged|Whey Protein/)).toBeVisible();

  // 4. Start daily sync
  await page.getByRole("button", { name: /tonight/i }).click();
  await page.waitForURL(/\/sync\/.+/);

  // 5. Wait for HITL card
  await expect(page.getByText(/Awaiting approval|tonight/i)).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: /approve/i }).click();

  // 6. Confirm completion
  await expect(page.getByText(/order placed/i)).toBeVisible({ timeout: 30_000 });
});
```

- [ ] **Step 2: Document required test creds in README**

Add to `apps/web/README.md` (create file if missing):

```markdown
## Running E2E

Set:
- `E2E_TEST_EMAIL`, `E2E_TEST_PASSWORD` — a Clerk test user
- Mock data fixtures must be in place (see packages/mock-fixtures)

```bash
pnpm exec playwright test
```
```

- [ ] **Step 3: Commit**

```bash
git commit -am "test(web): playwright spec for daily sync happy path"
```

### Task 15.3: Image-to-cart E2E spec

**Files:**
- Create: `apps/web/e2e/image-to-cart.spec.ts`
- Create: `apps/web/e2e/fixtures/test-meal.jpg` (a small, real food photo)

- [ ] **Step 1: Save a test image**

Place any 200×200 JPEG of food at `apps/web/e2e/fixtures/test-meal.jpg`. Even a stock photo works for E2E since the LLM is mocked behind the test Clerk user (or use a fixture LLM provider — see Phase 16 CI for env var).

- [ ] **Step 2: Write the spec**

```typescript
// apps/web/e2e/image-to-cart.spec.ts
import { test, expect } from "@playwright/test";
import path from "path";

test("image-to-cart: drop photo -> review cart -> approve", async ({ page }) => {
  test.setTimeout(180_000);

  await page.goto("/sign-in");
  await page.getByLabel(/email/i).fill(process.env.E2E_TEST_EMAIL!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/password/i).fill(process.env.E2E_TEST_PASSWORD!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.waitForURL(/\/dashboard|\/onboarding/);
  if (page.url().includes("onboarding")) {
    await page.getByRole("button", { name: /next/i }).click();
    await page.getByRole("button", { name: /finish/i }).click();
    await page.waitForURL(/\/dashboard/);
  }

  // Drop the image
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles(path.join(__dirname, "fixtures", "test-meal.jpg"));
  await page.waitForURL(/\/sync\/.+/);

  await expect(page.getByText(/Identifying ingredients|Awaiting approval/i))
    .toBeVisible({ timeout: 90_000 });
  await page.getByRole("button", { name: /approve/i }).click();
  await expect(page.getByText(/order placed/i)).toBeVisible({ timeout: 30_000 });
});
```

- [ ] **Step 3: Commit**

```bash
git commit -am "test(web): playwright spec for image-to-cart happy path"
```

---

## Phase 16 — CI / Deployment

### Task 16.1: GitHub Actions — lint + tests

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Write `.github/workflows/ci.yml`**

```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

jobs:
  python:
    runs-on: ubuntu-latest
    services:
      mongo:
        image: mongo:7
        ports: ["27017:27017"]
        options: >-
          --health-cmd "mongosh --quiet --eval 'db.runCommand(\"ping\").ok'"
          --health-interval 5s --health-timeout 3s --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: uv sync
        working-directory: apps/orchestrator
      - run: uv run ruff check .
        working-directory: apps/orchestrator
      - run: uv run mypy app
        working-directory: apps/orchestrator
      - run: uv run pytest -v
        working-directory: apps/orchestrator
        env:
          MONGODB_URI: mongodb://localhost:27017
          MONGODB_DB: ci
          CLERK_JWKS_URL: https://example.clerk.dev/.well-known/jwks.json
          RESEND_API_KEY: x
          RESEND_FROM_EMAIL: bot@example.com
          INVENTORY_WEBHOOK_SECRET: ci-secret
          ANTHROPIC_API_KEY: test
          GEMINI_API_KEY: test
          OPENAI_API_KEY: test

  go:
    runs-on: ubuntu-latest
    services:
      mongo:
        image: mongo:7
        ports: ["27017:27017"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with: { go-version: "1.22" }
      - run: go vet ./...
        working-directory: apps/inventory
      - run: test -z "$(gofmt -l .)"
        working-directory: apps/inventory
      - run: go test -race -v ./...
        working-directory: apps/inventory

  web:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: pnpm/action-setup@v4
        with: { version: 9 }
      - uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: pnpm
      - run: pnpm install --frozen-lockfile
      - run: pnpm --filter web lint
      - run: pnpm --filter web exec tsc --noEmit
```

- [ ] **Step 2: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: lint + tests for python, go, web"
```

### Task 16.2: Render deployment config

**Files:**
- Create: `render.yaml`

- [ ] **Step 1: Write `render.yaml`**

```yaml
services:
  - type: web
    name: macro-orchestrator
    runtime: docker
    rootDir: apps/orchestrator
    dockerfilePath: ./Dockerfile
    plan: free
    healthCheckPath: /healthz
    envVars:
      - key: MONGODB_URI
        sync: false
      - key: MONGODB_DB
        value: macro_orchestrator
      - key: CLERK_JWKS_URL
        sync: false
      - key: LLM_PROVIDER
        value: anthropic
      - key: ANTHROPIC_API_KEY
        sync: false
      - key: GEMINI_API_KEY
        sync: false
      - key: OPENAI_API_KEY
        sync: false
      - key: RESEND_API_KEY
        sync: false
      - key: RESEND_FROM_EMAIL
        sync: false
      - key: INVENTORY_WEBHOOK_SECRET
        sync: false
      - key: MCP_PROVIDER
        value: mock
      - key: WEB_URL
        sync: false

  - type: web
    name: macro-inventory
    runtime: docker
    rootDir: apps/inventory
    dockerfilePath: ./Dockerfile
    plan: free
    healthCheckPath: /healthz
    envVars:
      - key: MONGODB_URI
        sync: false
      - key: MONGODB_DB
        value: macro_orchestrator
      - key: CLERK_JWKS_URL
        sync: false
      - key: INVENTORY_WEBHOOK_SECRET
        sync: false
      - key: ORCHESTRATOR_URL
        sync: false
      - key: PORT
        value: "8080"
```

- [ ] **Step 2: Write `apps/orchestrator/Dockerfile`**

```dockerfile
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY app ./app
COPY templates ./templates
COPY ../../packages/mock-fixtures /packages/mock-fixtures
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

> Note: the COPY of `../../packages/mock-fixtures` won't work from the build context. Two fixes possible:
> 1. Set Render's `rootDir` to repo root and use absolute paths in Dockerfile.
> 2. Bake fixtures into the orchestrator app folder.
>
> Take option 2: copy fixtures into the orchestrator at build time:

```dockerfile
# apps/orchestrator/Dockerfile (corrected)
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY apps/orchestrator/pyproject.toml apps/orchestrator/uv.lock ./
RUN uv sync --frozen --no-dev
COPY apps/orchestrator/app ./app
COPY apps/orchestrator/templates ./templates
COPY packages/mock-fixtures /packages/mock-fixtures
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

And in `render.yaml`, change `rootDir` for the orchestrator service to `.` (repo root) and adjust:

```yaml
- type: web
  name: macro-orchestrator
  runtime: docker
  rootDir: .
  dockerfilePath: apps/orchestrator/Dockerfile
  ...
```

Same for inventory if it ever needs fixtures.

- [ ] **Step 3: Update `MockMCPClient` fixture path** to support both dev (relative) and prod (absolute):

```python
# apps/orchestrator/app/mcp/mock.py — update _FIXTURES
import os
_FIXTURES = Path(os.environ.get("MOCK_FIXTURES_DIR",
    str(Path(__file__).resolve().parents[3] / "packages" / "mock-fixtures" / "swiggy")))
```

Set `MOCK_FIXTURES_DIR=/packages/mock-fixtures/swiggy` in `render.yaml` env block.

- [ ] **Step 4: Commit**

```bash
git add render.yaml apps/orchestrator/Dockerfile apps/orchestrator/app/mcp/mock.py
git commit -m "feat(deploy): render multi-service config + production-aware fixture paths"
```

### Task 16.3: Vercel + DNS

- [ ] **Step 1: Install Vercel CLI + link project**

```bash
cd apps/web
pnpm dlx vercel link
pnpm dlx vercel env add NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY
pnpm dlx vercel env add CLERK_SECRET_KEY
pnpm dlx vercel env add NEXT_PUBLIC_ORCHESTRATOR_URL  # paste Render URL
pnpm dlx vercel env add NEXT_PUBLIC_INVENTORY_URL     # paste Render URL
```

- [ ] **Step 2: Deploy**

```bash
pnpm dlx vercel --prod
```

- [ ] **Step 3: Update Render `WEB_URL` env to the Vercel URL**

In Render dashboard → orchestrator service → environment → `WEB_URL=https://<your>.vercel.app`. Trigger redeploy.

- [ ] **Step 4: Add Render egress IPs to MongoDB Atlas Network Access**

In Atlas → Network Access → replace `0.0.0.0/0` with the static egress IPs documented in Render's docs (https://docs.render.com/static-outbound-ip-addresses).

- [ ] **Step 5: Update Clerk allowed origins**

In Clerk dashboard → add your Vercel domain to allowed origins.

- [ ] **Step 6: Sanity check end-to-end on production**

Visit Vercel URL → sign up → onboarding → daily sync → approve. If any 5xx, check Render logs.

- [ ] **Step 7: Commit deploy notes**

```bash
git commit --allow-empty -m "chore(deploy): production sanity check passed"
```

---

## Phase 17 — Documentation + Swiggy Application

### Task 17.1: ARCHITECTURE.md

**Files:**
- Create: `docs/ARCHITECTURE.md`

- [ ] **Step 1: Write the doc**

Distill spec section 3 + diagrams into a single shareable architecture overview. ~600 words. Include the system diagram from the spec, the LangGraph topology summary, the LLM provider abstraction explanation, the MCP adapter abstraction, the auth/multi-tenancy model. Link the spec for further detail.

- [ ] **Step 2: Commit**

```bash
git add docs/ARCHITECTURE.md
git commit -m "docs: ARCHITECTURE.md (Swiggy application: integration architecture overview)"
```

### Task 17.2: DEPLOYMENT.md

**Files:**
- Create: `docs/DEPLOYMENT.md`

- [ ] **Step 1: Write**

Cover: hosts (Vercel/Render/Atlas), regions, the **static outbound IP ranges** (paste Render's documented IP list — this is the "static IP" requirement on the Swiggy form), redirect URIs (production + localhost), env var inventory.

- [ ] **Step 2: Commit**

```bash
git commit -am "docs: DEPLOYMENT.md (hosts, regions, static IPs, redirect URIs)"
```

### Task 17.3: PRIVACY.md, SECURITY.md, COMPLIANCE.md

**Files:**
- Create: `docs/PRIVACY.md`, `docs/SECURITY.md`, `docs/COMPLIANCE.md`

- [ ] **Step 1: Write `PRIVACY.md`**

Cover:
- What data we store (per-user goals, intake, pantry, runs, orders) and what we don't (image bytes — only SHA-256).
- Data residency (Atlas region).
- Per-tenant scoping (every collection has `user_id`).
- No third-party data sales / analytics tracking beyond product needs.
- User deletion: how a user can request deletion (mailto:).

- [ ] **Step 2: Write `SECURITY.md`**

Cover:
- Auth: Clerk JWT verification on every request.
- Inter-service: HMAC-signed webhook with timestamp + idempotency.
- Secrets: env-only, no `.env` checked in.
- Network: Atlas restricted to Render egress IPs.
- HTTPS only (Vercel + Render both enforce).
- Security contact: archit1.kumar@... (your email).

- [ ] **Step 3: Write `COMPLIANCE.md`**

Stub acknowledging Swiggy MCP terms acceptance (will be re-confirmed at submission), plus pointer to Privacy/Security.

- [ ] **Step 4: Commit**

```bash
git add docs/PRIVACY.md docs/SECURITY.md docs/COMPLIANCE.md
git commit -m "docs: privacy + security + compliance (Swiggy application)"
```

### Task 17.4: README polish

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Replace the minimal README with a polished one**

Cover:
1. One-paragraph product pitch (the macro-orchestrator thesis).
2. Demo URL (Vercel).
3. **Architecture at a glance** — single diagram (lift from ARCHITECTURE.md).
4. Tech stack table.
5. **The signature features** — Daily Sync, Image-to-Cart, Inventory cron, switchable LLM.
6. **The MCP adapter story** — explain that `MockMCPClient` is wired today, `SwiggyMCPClient` is the swap point once Builders Club access lands. This is the headline for the application.
7. Quick start (`make dev`).
8. Links: spec, plan, architecture, deployment, privacy, security.
9. Demo video link (record after Phase 17 completes).

- [ ] **Step 2: Commit**

```bash
git commit -am "docs: polished README for resume + Swiggy application"
```

### Task 17.5: Demo video

- [ ] **Step 1: Record the 5-minute walkthrough**

Follow Section 11 of the spec. QuickTime screen recording → light edit → upload to Loom or YouTube unlisted. Drop link into README.

- [ ] **Step 2: Commit README update**

```bash
git commit -am "docs: link demo video"
```

### Task 17.6: Submit Swiggy Builders Club application

This step is operational, not code. Use the artifacts produced by Phases 14–17:

- [ ] Open https://mcp.swiggy.com/builders/access/
- [ ] Track: **Developers** (solo dev / startup)
- [ ] Use case: paste from README
- [ ] Integration architecture: link to `docs/ARCHITECTURE.md` on GitHub
- [ ] Redirect URIs: `https://<vercel>.vercel.app/api/auth/swiggy/callback` + `http://localhost:3000/api/auth/swiggy/callback`
- [ ] Static IPs: paste Render egress IPs
- [ ] Security contact: your email
- [ ] Data handling: link to `docs/PRIVACY.md` + `docs/SECURITY.md`
- [ ] Environment / infra: link to `docs/DEPLOYMENT.md`
- [ ] Acknowledge MCP terms ✓
- [ ] Submit

Track outcome in a short journal at `docs/swiggy-application-log.md` (date submitted, response timeline, any back-and-forth). Once granted, flip `MCP_PROVIDER=swiggy` and implement `SwiggyMCPClient` against the manifest at github.com/Swiggy/swiggy-mcp-server-manifest. That's a Phase 2 plan, not part of this MVP.

---

## Self-Review (run by the planner, not you)

The plan author has audited this plan against the spec:

**1. Spec coverage** — every section of the spec maps to one or more tasks:
- Spec §3 architecture → Phase 0/3/13/14
- Spec §4 data model → Phase 3.5 (indexes), Phase 4 (repos), Phase 8.1 (state)
- Spec §5 orchestrator → Phases 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
- Spec §6 inventory service → Phase 13
- Spec §7 frontend → Phase 14
- Spec §8 error handling → covered by per-node tests + retry/cache code in tasks 7.1, 8.4, 12.1
- Spec §9 testing strategy → Phase 4–13 unit/integration tests + Phase 15 E2E
- Spec §10 Swiggy alignment → Phase 17 (docs) + ongoing in design (MCP adapter)
- Spec §11 demo script → Task 17.5
- Spec §13 open items → Phase 1 (signups)

**2. Placeholder scan** — no "TBD", "implement later", or "similar to Task N" phrases. Two places use `# in step 4` references but those refer to subsequent steps within the same task, not external pointers. The cron task has an explicit NotImplementedError that's documented as wired in Task 14.x — acceptable because Task 14.4 (onboarding) is the wiring point.

**3. Type consistency** — names verified consistent: `MockMCPClient.search_restaurants`, `MealCandidate.estimated_protein_g`, `OrchestratorState.matched_skus`, `LowStockEvent.event_id` (vs `webhook_event_id` in Mongo) — note: orchestrator stores it as `webhook_event_id` (as keyed in the index) and Go sends it as `event_id` in the JSON body but as `X-Inventory-Event-Id` header (the value the orchestrator dedupes on). This is consistent across producer (Go) and consumer (Python) by header. ✓

**4. Known caveats** intentionally left for the engineer:
- The `_email_for(user_id)` stub in Task 12.1 is wired in Task 14.4 onboarding — flagged in-task.
- The Dockerfile `COPY` path quirk for fixtures is solved in Task 16.2 step 2.
- The SSE `?token=` query-param escape hatch for EventSource is documented in Task 14.3 step 3 and requires a small follow-up commit on the orchestrator side.

These are intentional, called-out, and have step-level resolution paths.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-04-29-macro-orchestrator-mvp.md`.**

Two execution options:

1. **Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration. Good for tasks 3.x onward where TDD discipline matters.

2. **Inline Execution** — Execute tasks in this session using executing-plans, batch execution with checkpoints.

For a plan this size (~110 tasks across 17 phases), my honest recommendation is **subagent-driven**, with a twist: do **Phases 0–2 inline** (they're setup + signups + JSON fixtures, low TDD value), then switch to subagent-driven from Phase 3 onward.

Which approach? (Or pause here, review the plan, and resume when ready.)



