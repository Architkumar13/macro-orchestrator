# Security

## Authentication

- The browser holds a short-lived JWT issued by **Clerk**.
- Both backends verify it independently by fetching the same JWKS:
  - Python: `python-jose` against `CLERK_JWKS_URL`.
  - Go: `github.com/MicahParks/keyfunc/v3` against the same URL.
- The verified `sub` claim is the only source of `user_id` — backends never
  trust a `user_id` from a request body or query string.
- The Server-Sent Events route accepts the same JWT either as
  `Authorization: Bearer <token>` (header) or `?token=<token>` (query) — the
  query form exists because the browser `EventSource` API can't set headers.
  Verification path is identical.

## Inter-service trust

- Inventory → Orchestrator: HMAC-SHA256-signed POST.
  - Body is signed with `INVENTORY_WEBHOOK_SECRET` (a 32-byte secret shared
    only between the two services).
  - Headers: `X-Inventory-Signature` (hex digest), `X-Inventory-Timestamp`
    (RFC3339), `X-Inventory-Event-Id` (idempotency key).
  - Orchestrator rejects if: signature mismatch, timestamp skew >5 minutes,
    or event ID has already been processed.
  - Idempotency is enforced via a unique index on
    `restock_events.webhook_event_id`.

## Secrets handling

- All secrets are env vars; nothing is checked into the repo.
- `.env.example` lists names only.
- In production, Render and Vercel store secrets at the platform level
  (`sync: false` in `render.yaml`).
- CI runs against placeholder values for any external secret; nothing real
  enters GitHub Actions.

## Network

- HTTPS everywhere (Vercel and Render both terminate TLS automatically).
- CORS is locked to a single `WEB_URL` origin on both backends:
  - Orchestrator: FastAPI `CORSMiddleware(allow_origins=[WEB_URL])`.
  - Inventory: `go-chi/cors` with `AllowedOrigins=[WEB_URL]`.
- MongoDB Atlas Network Access: free tier today allows `0.0.0.0/0`. On a
  paid Render plan, swap to Render's published egress IP list.

## LLM safety

- Image bytes flow only into the LLM provider's vision endpoint and are
  dropped from graph state immediately after extraction.
- LLM JSON output is validated against Pydantic schemas before any state
  mutation. Failed validation marks the meal `nutrition_unverified=true`
  and lets it through rather than retrying indefinitely.

## Vulnerability disclosure

Email `archit1.kumar@ril.com` with details. Please do not file public
GitHub issues for security reports.

## Audit trail

Every orchestration run lands in `orchestration_runs` with per-node state
snapshots. Webhook events land in `restock_events` keyed by event ID. Both
collections are append-mostly and act as the audit log.
