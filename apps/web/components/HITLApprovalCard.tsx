"use client";

import { useState } from "react";
import Image from "next/image";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";

type Item = {
  name?: string;
  item_id?: string;
  qty: number;
  price_inr: number;
  thumbnail_url?: string | null;
};

type ProposedOrder = {
  type: "food" | "instamart";
  items: Item[];
  total_inr: number;
  nutrition_summary?: { protein_g?: number; calories?: number } | null;
};

export function HITLApprovalCard({
  proposedId,
  onDecision,
  kind,
}: {
  proposedId: string;
  onDecision: (decision: "approved" | "rejected") => void;
  /** When set, this card represents a cart-driven (non-FSM) HITL —
   * approve hits /api/v1/proposed-orders/{id}/approve. Without it we use
   * the legacy daily-sync /api/v1/orders/{id}/{action} endpoint. */
  kind?: "food" | "grocery";
}) {
  const api = useApi();
  const [busy, setBusy] = useState(false);
  const { data, isLoading } = useQuery<ProposedOrder>({
    queryKey: ["proposed", proposedId],
    queryFn: () =>
      api.orch(`/api/v1/proposed-orders/${proposedId}`) as Promise<ProposedOrder>,
    enabled: !!proposedId,
  });

  async function decide(action: "approve" | "reject") {
    setBusy(true);
    try {
      if (kind && action === "approve") {
        await api.orch(`/api/v1/proposed-orders/${proposedId}/approve`, {
          method: "POST",
          body: JSON.stringify({}),
        });
      } else {
        // Reject path and the daily-sync approve path share the legacy route.
        await api.orch(`/api/v1/orders/${proposedId}/${action}`, {
          method: "POST",
        });
      }
      onDecision(action === "approve" ? "approved" : "rejected");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Decision failed");
    } finally {
      setBusy(false);
    }
  }

  if (isLoading || !data) return null;

  return (
    <Card className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold">
          {data.type === "food" ? "Tonight's recommendation" : "Your Instamart cart"}
        </h3>
        <Badge variant="secondary">Awaiting approval</Badge>
      </div>
      <div className="space-y-2">
        {data.items?.map((it, i) => (
          <div key={i} className="flex justify-between text-sm">
            <span className="flex items-center">
              {it.thumbnail_url ? (
                <Image
                  src={it.thumbnail_url}
                  alt=""
                  width={32}
                  height={32}
                  className="inline-block mr-2 rounded"
                />
              ) : null}
              {it.name || it.item_id} × {it.qty}
            </span>
            <span>₹{it.price_inr * (it.qty || 1)}</span>
          </div>
        ))}
      </div>
      <div className="border-t pt-2 flex justify-between font-semibold">
        <span>Total</span>
        <span>₹{data.total_inr}</span>
      </div>
      {data.nutrition_summary ? (
        <p className="text-sm text-muted-foreground">
          ~{Math.round(data.nutrition_summary.protein_g ?? 0)}g protein,{" "}
          {Math.round(data.nutrition_summary.calories ?? 0)} cal
        </p>
      ) : null}
      <div className="flex gap-2">
        <Button onClick={() => decide("approve")} disabled={busy}>
          Approve
        </Button>
        <Button
          variant="outline"
          onClick={() => decide("reject")}
          disabled={busy}
        >
          Reject
        </Button>
      </div>
    </Card>
  );
}
