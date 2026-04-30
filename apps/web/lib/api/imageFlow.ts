import { RunResultsSchema, type RunResults } from "@/lib/schemas";

type Fetcher = (path: string, init?: RequestInit) => Promise<unknown>;

/**
 * POST /api/v1/image-flow with a multipart image upload. Returns the run_id;
 * the caller should then subscribe to /api/v1/sync/{run_id}/events for the
 * cooking-state stream and finally fetchRunResults once the `ready` frame
 * arrives.
 */
export async function startImageFlow(
  orch: Fetcher,
  image: File,
): Promise<{ run_id: string }> {
  const form = new FormData();
  form.append("image", image);
  const res = await orch("/api/v1/image-flow", { method: "POST", body: form });
  return res as { run_id: string };
}

/** GET /api/v1/sync/{runId}/results — 404 until the assembler persists. */
export async function fetchRunResults(
  orch: Fetcher,
  runId: string,
): Promise<RunResults> {
  const data = await orch(`/api/v1/sync/${runId}/results`);
  return RunResultsSchema.parse(data);
}
