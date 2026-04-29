# Deployment

This is both the engineering walkthrough and the integration architecture
summary that goes onto the Swiggy Builders Club application form.

## Hosts and regions

| Component | Host | Plan | Region |
| --- | --- | --- | --- |
| `apps/web` (Next.js) | Vercel | Hobby | global edge |
| `apps/orchestrator` (FastAPI) | Render (Docker) | Free | Singapore |
| `apps/inventory` (Go) | Render (Docker) | Free | Singapore |
| MongoDB | Atlas M0 | Free | Mumbai (`ap-south-1`) |
| Auth | Clerk | Free | global |
| Email | Resend | Free | global |

Render Singapore is chosen for proximity to Atlas Mumbai (∼60 ms RTT).

## Egress / static outbound IPs

Render publishes a fixed list of egress IP addresses per region:
<https://docs.render.com/static-outbound-ip-addresses>

These are the IPs Swiggy will whitelist on its side. They are also the IPs to
allow on Atlas Network Access (replacing `0.0.0.0/0` once on a paid plan).
Free-tier plans share egress with the rest of the region's free fleet — list
is still published; treat it as the worst-case allow-list and tighten on
upgrade.

## Redirect URIs

For OAuth/MCP callbacks (when `SwiggyMCPClient` lands):

- Production: `https://<vercel-domain>/api/auth/swiggy/callback`
- Local dev:  `http://localhost:3000/api/auth/swiggy/callback`

Both forms get registered with Swiggy at submission time. Until then no
callback route is wired — the mock client doesn't need one.

## Environment variable inventory

Secrets are env-only; nothing checked into the repo. `.env.example` at the
repo root lists the dev variants.

### `apps/orchestrator`

| Var | Set by | Notes |
| --- | --- | --- |
| `MONGODB_URI` | Atlas | SRV connection string |
| `MONGODB_DB` | render.yaml | `macro_orchestrator` |
| `CLERK_JWKS_URL` | Clerk | JWKS endpoint, not the secret key |
| `LLM_PROVIDER` | render.yaml | `anthropic` (default) / `gemini` / `openai` |
| `ANTHROPIC_API_KEY` | Anthropic | required when `LLM_PROVIDER=anthropic` |
| `GEMINI_API_KEY` | Google | required when `LLM_PROVIDER=gemini` |
| `OPENAI_API_KEY` | OpenAI | required when `LLM_PROVIDER=openai` |
| `RESEND_API_KEY` | Resend | for daily-nudge cron |
| `RESEND_FROM_EMAIL` | Resend | verified sender |
| `INVENTORY_WEBHOOK_SECRET` | shared | HMAC secret; must match inventory |
| `MCP_PROVIDER` | render.yaml | `mock` today, `swiggy` once approved |
| `MOCK_FIXTURES_DIR` | render.yaml | `/packages/mock-fixtures/swiggy` in prod |
| `WEB_URL` | Vercel | the Vercel domain — drives CORS allow-list |

### `apps/inventory`

| Var | Set by | Notes |
| --- | --- | --- |
| `MONGODB_URI` | Atlas | same cluster as orchestrator |
| `MONGODB_DB` | render.yaml | shared DB |
| `CLERK_JWKS_URL` | Clerk | same JWKS as orchestrator |
| `INVENTORY_WEBHOOK_SECRET` | shared | must match orchestrator |
| `ORCHESTRATOR_URL` | Render | orchestrator's Render URL |
| `WEB_URL` | Vercel | drives CORS allow-list |
| `PORT` | render.yaml | `8080` |

### `apps/web`

| Var | Set by | Notes |
| --- | --- | --- |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Clerk | safe to ship to browser |
| `CLERK_SECRET_KEY` | Clerk | server-only |
| `NEXT_PUBLIC_ORCHESTRATOR_URL` | Render | orchestrator URL |
| `NEXT_PUBLIC_INVENTORY_URL` | Render | inventory URL |
| `NEXT_PUBLIC_CLERK_SIGN_IN_URL` | Vercel | `/sign-in` if catch-all route added |

---

## Operational walkthrough

### 1. MongoDB Atlas

1. Create a project + M0 free cluster in `ap-south-1` (Mumbai).
2. Add a database user; copy the SRV connection string into `MONGODB_URI`.
3. **Network Access**: free tier shares egress IPs across users, so until you
   upgrade Render allow `0.0.0.0/0`. On a paid Render plan, replace with the
   documented egress list.

### 2. Clerk

1. Create an application; capture publishable key, secret key, JWKS URL.
2. After Vercel ships, add the Vercel domain to **Allowed origins**.
3. (Optional, required for E2E) add a catch-all sign-in route in the web app
   so `/sign-in` resolves — see `apps/web/README.md`.

### 3. Render (orchestrator + inventory)

1. New Blueprint → point at this repo. Render auto-discovers `render.yaml`.
2. Fill the `sync: false` env vars per the inventory table above. Use a
   placeholder for `WEB_URL` until Vercel ships.
3. Deploy. Both services expose `/healthz`; Render gates rollout on it.

The orchestrator image is built with `rootDir: .` so the build context is
the repo root — that lets `packages/mock-fixtures` land at
`/packages/mock-fixtures` inside the container, where `MOCK_FIXTURES_DIR`
points the mock MCP client.

### 4. Vercel (web)

`apps/web/vercel.json` declares: `framework: nextjs`, `installCommand: cd ../..
&& pnpm install --frozen-lockfile`, `buildCommand: next build`.

1. Import the Git repo on Vercel.
2. **Root Directory** → `apps/web`.
3. Enable **Include source files outside of the Root Directory** so the
   workspace install can reach the monorepo root.
4. Set the env vars from the web table above. Deploy.

### 5. Post-deploy plumbing

1. Update Render's `WEB_URL` (orchestrator + inventory) to the Vercel URL →
   redeploy → CORS now allows that origin.
2. Add the Vercel domain to Clerk allowed origins.
3. Sanity check: sign up → onboarding → daily sync → approve. Watch Render
   logs for 5xx.

---

## CI

`.github/workflows/ci.yml` runs lint + tests for all three services on push
to `main` and on every PR. It does not deploy — Render and Vercel each watch
the repo independently and ship on green `main`.
