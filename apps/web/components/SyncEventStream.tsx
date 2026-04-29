"use client";

import { CheckCircle2, Circle, AlertCircle } from "lucide-react";
import type { SSEEvent } from "@/lib/schemas";

const NODE_LABELS: Record<string, string> = {
  assessor: "Reading your macros for today",
  fetcher: "Searching nearby restaurants",
  validator: "Validating nutrition (LLM)",
  recommender: "Picking the best fit",
  extractor: "Identifying ingredients",
  procurement: "Matching to Instamart SKUs",
  cart_builder: "Building your cart",
  executor: "Placing order",
};

export function SyncEventStream({ events }: { events: SSEEvent[] }) {
  const seenNodes = new Set(
    events.filter((e) => e.type === "node").map((e) => e.node),
  );
  const isError = events.some((e) => e.type === "error");
  return (
    <ol className="space-y-2">
      {Object.entries(NODE_LABELS).map(([key, label]) => {
        const done = seenNodes.has(key);
        const Icon = isError && !done ? AlertCircle : done ? CheckCircle2 : Circle;
        return (
          <li key={key} className="flex items-center gap-2 text-sm">
            <Icon
              className={`h-4 w-4 ${done ? "text-green-600" : "text-muted-foreground"}`}
            />
            <span className={done ? "" : "text-muted-foreground"}>{label}</span>
          </li>
        );
      })}
    </ol>
  );
}
