"use client";

import { useAuth } from "@clerk/nextjs";

const ORCH = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL!;
const INV = process.env.NEXT_PUBLIC_INVENTORY_URL!;

export function useApi() {
  const { getToken } = useAuth();

  async function authedFetch(
    base: string,
    path: string,
    init: RequestInit = {},
  ): Promise<unknown> {
    const token = await getToken();
    const headers = new Headers(init.headers);
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (
      init.body &&
      !headers.has("Content-Type") &&
      !(init.body instanceof FormData)
    ) {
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
