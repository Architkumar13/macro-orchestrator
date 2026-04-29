# Privacy

## What we store

Per-user, all keyed on the Clerk subject `user_id`:

| Collection | Owner | Contents |
| --- | --- | --- |
| `users` | orchestrator | Clerk subject, timezone |
| `goals` | orchestrator | protein/calorie/budget targets |
| `intake_logs` | orchestrator | what the user logged eating + LLM-derived macros |
| `pantry_items` | inventory | item name, current quantity, threshold |
| `consumption_events` | inventory | quantity consumed, timestamp |
| `restock_events` | orchestrator | low-stock signals from inventory |
| `orchestration_runs` | orchestrator | per-run state snapshots (audit trail) |
| `proposed_orders` | orchestrator | what the agent suggested |
| `orders` | orchestrator | confirmation IDs from the MCP commerce backend |
| `nutrition_cache` | orchestrator | SHA-256-keyed macro estimates (TTL 24h) |

Every collection has a `user_id` field; every repository method takes
`user_id` as a parameter. There is no global query.

## What we do not store

- **Raw food images.** The image-to-cart flow accepts image bytes only as a
  runtime input. The `IngredientExtractor` node hashes the bytes
  (SHA-256), passes them to the LLM, then drops them from graph state. Only
  the hash and the extracted ingredient list persist. Image bytes are not
  written to disk and are not checkpointed past the first node boundary.
- **Email content.** The daily-nudge mailer renders a Jinja template and
  hands it to Resend. We don't keep a copy of the rendered email.
- **Third-party analytics.** No GA, Segment, Posthog, or session-replay
  tooling is wired in.

## Data residency

- MongoDB Atlas: M0 cluster in `ap-south-1` (Mumbai).
- Render: Singapore region (orchestrator + inventory).
- Vercel: global edge.
- Clerk: hosted by Clerk; their ToS apply to identity records.
- Resend: hosted by Resend; their ToS apply to delivered email.

## Per-tenant scoping

- Every Mongo collection is keyed on `user_id` (Clerk subject).
- Every repository method accepts `user_id` and filters on it.
- Backend routes derive `user_id` from a verified Clerk JWT — never from a
  request body or query param. (The SSE `?token=` escape hatch verifies the
  same way; it doesn't accept a raw `user_id`.)

## Third-party services

- **Clerk** — auth.
- **Resend** — transactional email (daily nudge).
- **Anthropic / Google / OpenAI** — selected via `LLM_PROVIDER`. They see the
  user's free-text food descriptions and uploaded images for the duration of
  a single call. We don't share account identifiers; calls go out under a
  service API key.
- **MongoDB Atlas** — primary store.

We do not sell user data or use it for any purpose other than running the
service.

## User deletion / data export

There is no in-app deletion endpoint in the MVP. To request deletion, email
`archit1.kumar@ril.com`. The operator deletes by `user_id` across all
collections in both services. Atlas backups are purged after the cluster's
default retention window.

## Children

The service is intended for adults tracking macronutrients. We do not
knowingly collect data from anyone under 13.

## Contact

archit1.kumar@ril.com
