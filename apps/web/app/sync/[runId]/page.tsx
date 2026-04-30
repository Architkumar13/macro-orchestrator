"use client";

import { useAuth } from "@clerk/nextjs";
import { useEffect, useState } from "react";

import { ChoiceScreen } from "@/components/ChoiceScreen";
import { CookingPill } from "@/components/CookingPill";
import { HITLApprovalCard } from "@/components/HITLApprovalCard";
import { Card } from "@/components/ui/card";
import { useApi } from "@/lib/api";
import { fetchRunResults } from "@/lib/api/imageFlow";
import type { RunResults } from "@/lib/schemas";
import { useSSE } from "@/lib/sse";

interface PageProps {
  params: Promise<{ runId: string }>;
}

const ORCH = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL!;

/**
 * Run page for both daily_sync and cook_or_order graphs.
 * - During the run: shows the CookingPill driven by `cooking_state` events.
 * - cook_or_order finish: shows ChoiceScreen (Let's Order / Let's Cook).
 * - daily_sync finish or HITL pause: surfaces HITLApprovalCard / status.
 * - Errors: red banner.
 */
export default function SyncRunPage({ params }: PageProps) {
  const [runId, setRunId] = useState<string | null>(null);
  useEffect(() => {
    params.then(({ runId }) => setRunId(runId));
  }, [params]);

  const { getToken } = useAuth();
  const api = useApi();

  const url = runId ? `${ORCH}/api/v1/sync/${runId}/events` : null;
  const { events } = useSSE(url, getToken);

  const cookingEvent = [...events].reverse().find((e) => e.type === "cooking_state");
  const readyEvent = events.find((e) => e.type === "ready");
  const awaitingEvent = events.find((e) => e.type === "awaiting_hitl");
  const errorEvent = events.find((e) => e.type === "error");
  const doneEvent = events.find((e) => e.type === "done");

  const [results, setResults] = useState<RunResults | null>(null);
  useEffect(() => {
    if (!readyEvent || !runId) return;
    fetchRunResults(api.orch, runId)
      .then(setResults)
      .catch(() => {
        // surface a soft fallback; the user can still navigate to /order or /cook
        // if the page doesn't load results in time.
      });
  }, [readyEvent, runId, api.orch]);

  if (!runId) {
    return (
      <div className="container mx-auto max-w-2xl py-16 text-center text-muted-foreground">
        Loading…
      </div>
    );
  }

  if (errorEvent) {
    return (
      <div className="container mx-auto max-w-2xl py-16">
        <Card className="bg-red-50 p-6">
          <p className="font-semibold">Something went wrong</p>
          <p className="mt-1 text-sm">{errorEvent.message}</p>
        </Card>
      </div>
    );
  }

  if (awaitingEvent) {
    return (
      <div className="container mx-auto max-w-2xl py-10">
        <HITLApprovalCard
          proposedId={awaitingEvent.proposed_order_id}
          onDecision={() => {}}
        />
      </div>
    );
  }

  if (readyEvent && results) {
    return (
      <div className="container mx-auto max-w-3xl py-10">
        <ChoiceScreen runId={runId} dishName={results.dish_name} />
      </div>
    );
  }

  // daily_sync legacy terminal: just show a tiny status (Phase 8 will give
  // it a richer view; this preserves the legacy behaviour for now).
  if (doneEvent) {
    return (
      <div className="container mx-auto max-w-2xl py-16 text-center">
        <p className="text-muted-foreground">Done.</p>
      </div>
    );
  }

  const pill = cookingEvent ?? {
    label: "Tasting the picture",
    step: 1,
    of: 3,
  };

  return (
    <div className="container mx-auto max-w-2xl py-10">
      <CookingPill label={pill.label} step={pill.step} of={pill.of} />
    </div>
  );
}
