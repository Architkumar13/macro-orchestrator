"use client";
import { useState } from "react";

import { HITLApprovalCard } from "@/components/HITLApprovalCard";
import { useUserSSE } from "@/lib/useUserSSE";

interface Pending {
  id: string;
  kind: "food" | "grocery";
}

/**
 * Floating approval card driven by user-channel `awaiting_hitl` events
 * (cart-driven HITL — daily_sync still uses the per-run page card).
 * Auto-dismisses on `order_placed` so the user gets a clean handoff.
 */
export function HITLToaster() {
  const [pending, setPending] = useState<Pending | null>(null);

  useUserSSE((event) => {
    if (event.type === "awaiting_hitl") {
      setPending({ id: event.proposed_order_id, kind: event.kind });
    } else if (event.type === "order_placed") {
      setPending(null);
    }
  });

  if (!pending) return null;
  return (
    <div className="fixed bottom-4 right-4 z-40 max-w-md">
      <HITLApprovalCard
        proposedId={pending.id}
        kind={pending.kind}
        onDecision={() => setPending(null)}
      />
    </div>
  );
}
