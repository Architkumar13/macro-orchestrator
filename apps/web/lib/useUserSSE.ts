"use client";
import { useAuth } from "@clerk/nextjs";
import { useEffect, useRef } from "react";

const ORCH = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL!;

export type UserSSEEvent =
  | {
      type: "cart_updated";
      cart_kind: "food" | "grocery";
      count: number;
      total_inr: number;
    }
  | {
      type: "awaiting_hitl";
      proposed_order_id: string;
      kind: "food" | "grocery";
    }
  | { type: "order_placed"; order_id: string; kind: "food" | "grocery" };

/**
 * Subscribe to /api/v1/users/me/events for cross-run user events: dual cart
 * badge updates from add/remove and the post-checkout awaiting_hitl /
 * order_placed sequence.
 *
 * The handler is captured in a ref so the EventSource isn't torn down each
 * time the parent re-renders with a new closure.
 */
export function useUserSSE(onEvent: (e: UserSSEEvent) => void): void {
  const { getToken } = useAuth();
  const handlerRef = useRef(onEvent);
  useEffect(() => {
    handlerRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    let es: EventSource | null = null;
    let cancelled = false;
    (async () => {
      const token = await getToken();
      if (cancelled || !token) return;
      es = new EventSource(
        `${ORCH}/api/v1/users/me/events?token=${token}`,
      );
      es.addEventListener("message", (ev: MessageEvent<string>) => {
        try {
          const data = JSON.parse(ev.data);
          if (data?.type) handlerRef.current(data as UserSSEEvent);
        } catch {
          // keepalive (`data: `) or non-JSON — ignore
        }
      });
    })();
    return () => {
      cancelled = true;
      es?.close();
    };
  }, [getToken]);
}
