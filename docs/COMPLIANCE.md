# Compliance

This is the MVP project's compliance posture as it relates to the Swiggy
Builders Club application. It will be re-confirmed at submission time.

## Swiggy MCP

- We will accept Swiggy's MCP terms when submitting the Builders Club
  application form.
- Today the system runs against `MockMCPClient`, which reads from
  `packages/mock-fixtures/`. No live Swiggy traffic is generated.
- When access is granted, `SwiggyMCPClient` will be implemented against the
  manifest at <https://github.com/Swiggy/swiggy-mcp-server-manifest> and
  `MCP_PROVIDER` will be flipped to `swiggy`. The abstraction boundary is
  the `MCPCommerceClient` Protocol — no other code path changes.

## Privacy and security

See [`PRIVACY.md`](PRIVACY.md) and [`SECURITY.md`](SECURITY.md) for the
detailed posture: per-tenant scoping, secret handling, JWT verification,
HMAC-signed inter-service traffic, data residency.

## Logging and audit

- `orchestration_runs` is the per-run audit log.
- `restock_events` is the inter-service webhook audit log (idempotency-keyed).
- Render and Vercel keep platform-level access logs.

## Data retention

- Atlas backups follow Atlas default retention.
- `nutrition_cache` has a 24h TTL.
- No automated retention policy on user data — see PRIVACY.md for deletion.

## Contact

archit1.kumar@ril.com
