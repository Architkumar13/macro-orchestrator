"use client";

import { useState } from "react";
import { useAuth } from "@clerk/nextjs";
import { useParams, useRouter } from "next/navigation";
import { Card } from "@/components/ui/card";
import { useSSE } from "@/lib/sse";
import { SyncEventStream } from "@/components/SyncEventStream";
import { HITLApprovalCard } from "@/components/HITLApprovalCard";

export default function SyncPage() {
  const { runId } = useParams<{ runId: string }>();
  const { getToken } = useAuth();
  const router = useRouter();
  const [decision, setDecision] = useState<"approved" | "rejected" | null>(null);

  const orchURL = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL!;
  const { events } = useSSE(
    `${orchURL}/api/v1/sync/${runId}/events`,
    getToken,
  );

  const awaiting = events.find((e) => e.type === "awaiting_hitl");
  const finalEvent = events.find((e) => e.type === "done");
  const errorEvent = events.find((e) => e.type === "error");

  return (
    <div className="container mx-auto max-w-2xl py-10 space-y-6">
      <h1 className="text-2xl font-bold">Live run</h1>
      <Card className="p-6">
        <SyncEventStream events={events} />
      </Card>

      {awaiting && !decision ? (
        <HITLApprovalCard
          proposedId={awaiting.proposed_order_id}
          onDecision={setDecision}
        />
      ) : null}

      {decision === "approved" && finalEvent?.final_order_id ? (
        <Card className="p-6 bg-green-50">
          <p className="font-semibold">Order placed!</p>
          <p className="text-sm text-muted-foreground mt-1">
            Reference: {finalEvent.final_order_id}
          </p>
        </Card>
      ) : null}

      {decision === "rejected" ? (
        <Card className="p-6">
          <p>
            Order rejected.{" "}
            <button
              onClick={() => router.push("/dashboard")}
              className="underline"
            >
              Back to dashboard
            </button>
          </p>
        </Card>
      ) : null}

      {errorEvent ? (
        <Card className="p-6 bg-red-50">
          <p className="font-semibold">Something went wrong</p>
          <p className="text-sm">{errorEvent.message}</p>
        </Card>
      ) : null}
    </div>
  );
}
