# Future Tasks (Deferred from MVP Plan)

Items pulled out of the MVP execution order. Spec stays in the plan file; this doc is the queue for "do this later".

---

## Phase 12 — Daily Nudge Cron (APScheduler)

**Status:** Deferred — 2026-04-30

**Source:** [`docs/superpowers/plans/2026-04-29-macro-orchestrator-mvp.md`](plans/2026-04-29-macro-orchestrator-mvp.md) → "Phase 12 — Daily Nudge Cron (APScheduler)"

**What it does (one-liner):** Hourly APScheduler tick inside the orchestrator's FastAPI lifespan that fans out per-user 5pm-local. For each due user, runs `daily_sync` up to the HITL interrupt and emails a Resend nudge with an approval link to `{web_url}/sync/{run_id}`; user clicks → web app resumes the same `run_id` checkpoint.

**Why deferred:** Routes (Phase 11), Go inventory (Phase 13), and the frontend (Phase 14) deliver more visible value first. The cron has a hard dependency on Phase 14 Task 14.4 (onboarding writes `email_primary` to the users collection) — `_email_for(user_id)` raises `NotImplementedError` until then.

**Earliest pickup point:** After Phase 14 Task 14.4. Ideally after Phase 14 is fully done so onboarding flows are testable end-to-end.

**Tasks (from plan):**
- 12.1 Daily nudge job (`app/cron/daily_nudge.py` + `tests/unit/test_daily_nudge.py` + lifespan wiring in `main.py`)
- 12.2 Push the orchestrator and verify nothing is broken

**Nothing else depends on it.** The Go threshold-scanner cron in Phase 13 is independent.
