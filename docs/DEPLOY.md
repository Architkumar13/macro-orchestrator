# Deployment Guide

Three components, three hosts:

| Service | Host | Config file |
| --- | --- | --- |
| `apps/orchestrator` (FastAPI) | Render (Docker) | `render.yaml` |
| `apps/inventory` (Go) | Render (Docker) | `render.yaml` |
| `apps/web` (Next.js) | Vercel | `apps/web/vercel.json` |

Plus MongoDB Atlas and Clerk for shared infra.

---

## 1. MongoDB Atlas

1. Create a project + free-tier cluster.
2. Create a database user; copy the SRV connection string into `MONGODB_URI`
   (used by both orchestrator and inventory).
3. **Network Access**: Render does not expose static egress IPs on the free
   tier. For initial cutover allow `0.0.0.0/0` (anywhere). Tighten to Render's
   documented static outbound IPs once on a paid plan.

## 2. Clerk

1. Create an application; copy:
   - `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` (web)
   - `CLERK_SECRET_KEY` (web, for server-side Clerk SDK calls)
   - JWKS URL → `CLERK_JWKS_URL` (orchestrator + inventory)
2. After the Vercel domain is known, add it to Clerk's **Allowed origins**.

## 3. Render (orchestrator + inventory)

1. New Blueprint → point at this repo. Render auto-discovers `render.yaml`.
2. Fill the `sync: false` env vars in each service:
   - **macro-orchestrator**: `MONGODB_URI`, `CLERK_JWKS_URL`,
     `ANTHROPIC_API_KEY` (and/or `GEMINI_API_KEY` / `OPENAI_API_KEY` if
     `LLM_PROVIDER` is changed), `RESEND_API_KEY`, `RESEND_FROM_EMAIL`,
     `INVENTORY_WEBHOOK_SECRET`, `WEB_URL` (placeholder until Vercel ships).
   - **macro-inventory**: `MONGODB_URI`, `CLERK_JWKS_URL`,
     `INVENTORY_WEBHOOK_SECRET` (must match orchestrator),
     `ORCHESTRATOR_URL` (the Render URL of macro-orchestrator), `WEB_URL`.
3. Deploy. Health checks at `/healthz` will gate the rollout.

Note: the orchestrator image is built with `rootDir: .` so the build context
is the repo root and `packages/mock-fixtures` lands at
`/packages/mock-fixtures` inside the container; `MOCK_FIXTURES_DIR` is wired
to that path.

## 4. Vercel (web)

The repo ships `apps/web/vercel.json` with:

- `framework: nextjs`
- `installCommand: cd ../.. && pnpm install --frozen-lockfile` (resolves the
  pnpm workspace from the monorepo root)
- `buildCommand: next build`

### Project setup

1. Import the Git repo on Vercel.
2. **Root Directory** → `apps/web`.
3. Enable **Include source files outside of the Root Directory** so the
   workspace install can reach the monorepo root.
4. Environment variables:
   - `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`
   - `CLERK_SECRET_KEY`
   - `NEXT_PUBLIC_CLERK_SIGN_IN_URL=/sign-in` (only if you've added the
     catch-all sign-in route — see `apps/web/README.md`)
   - `NEXT_PUBLIC_ORCHESTRATOR_URL` → Render orchestrator URL
   - `NEXT_PUBLIC_INVENTORY_URL` → Render inventory URL
5. Deploy.

### Post-deploy plumbing

After Vercel assigns a URL:

1. Update Render's `WEB_URL` (orchestrator + inventory) to that URL → triggers
   redeploy → CORS now allows the Vercel origin.
2. Add the Vercel domain to Clerk's allowed origins.
3. Sanity check: sign up → onboarding → daily sync → approve. Watch Render
   logs for any 5xx.

---

## CI

`.github/workflows/ci.yml` runs lint + tests for all three services on push
to `main` and on every PR. It does not deploy — Render and Vercel each watch
the repo independently.
