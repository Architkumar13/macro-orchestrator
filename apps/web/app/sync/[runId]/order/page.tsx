"use client";
import { useEffect, useMemo, useState } from "react";

import { RestaurantCard } from "@/components/RestaurantCard";
import { useApi } from "@/lib/api";
import { fetchRunResults } from "@/lib/api/imageFlow";
import {
  MacrosRemainingSchema,
  type MacrosRemaining,
  type RunResults,
} from "@/lib/schemas";

interface PageProps {
  params: Promise<{ runId: string }>;
}

/**
 * Restaurants serving the identified dish. The "Goal-friendly" toggle (default
 * ON) sorts by closeness to the user's remaining calorie headroom and pushes
 * over-budget options to the bottom — items without macro estimates fall in
 * neutrally at the end. Spec §6.3 / §7.6.
 */
export default function OrderPage({ params }: PageProps) {
  const [runId, setRunId] = useState<string | null>(null);
  useEffect(() => {
    params.then(({ runId }) => setRunId(runId));
  }, [params]);

  const api = useApi();
  const [results, setResults] = useState<RunResults | null>(null);
  const [remaining, setRemaining] = useState<MacrosRemaining | null>(null);
  const [goalFriendly, setGoalFriendly] = useState(true);

  const orch = api.orch;
  useEffect(() => {
    if (!runId) return;
    fetchRunResults(orch, runId).then(setResults).catch(() => {});
    orch("/api/v1/macros/remaining")
      .then((d) => setRemaining(MacrosRemainingSchema.parse(d)))
      .catch(() => {});
  }, [runId, orch]);

  const sorted = useMemo(() => {
    if (!results) return [];
    if (!goalFriendly || !remaining) return results.restaurants;
    const target = remaining.remaining_calories;
    return [...results.restaurants].sort((a, b) => {
      const ac = a.estimated_calories ?? Number.POSITIVE_INFINITY;
      const bc = b.estimated_calories ?? Number.POSITIVE_INFINITY;
      const aOver = ac > target ? 1 : 0;
      const bOver = bc > target ? 1 : 0;
      if (aOver !== bOver) return aOver - bOver;
      return Math.abs(ac - target) - Math.abs(bc - target);
    });
  }, [results, remaining, goalFriendly]);

  if (!runId || !results) {
    return (
      <div className="container mx-auto py-12 text-center text-muted-foreground">
        Loading…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">
          Restaurants for{" "}
          <span className="text-orange-600">{results.dish_name}</span>
        </h1>
        {remaining && (
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={goalFriendly}
              onChange={(e) => setGoalFriendly(e.target.checked)}
              className="h-4 w-4 rounded border-gray-300"
            />
            <span>
              Goal-friendly{" "}
              <span className="text-muted-foreground">
                ({remaining.remaining_calories} kcal headroom)
              </span>
            </span>
          </label>
        )}
      </div>
      {sorted.length === 0 ? (
        <p className="text-muted-foreground">
          No restaurants found for this dish.
        </p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {sorted.map((r) => (
            <RestaurantCard key={r.item.id} restaurant={r} runId={runId} />
          ))}
        </div>
      )}
    </div>
  );
}
