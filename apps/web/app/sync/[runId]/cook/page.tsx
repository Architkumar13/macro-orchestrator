"use client";
import { useEffect, useState } from "react";

import { RecipeCard } from "@/components/RecipeCard";
import { useApi } from "@/lib/api";
import { fetchRunResults } from "@/lib/api/imageFlow";
import type { RunResults } from "@/lib/schemas";

interface PageProps {
  params: Promise<{ runId: string }>;
}

export default function CookPage({ params }: PageProps) {
  const [runId, setRunId] = useState<string | null>(null);
  useEffect(() => {
    params.then(({ runId }) => setRunId(runId));
  }, [params]);

  const api = useApi();
  const orch = api.orch;
  const [results, setResults] = useState<RunResults | null>(null);

  useEffect(() => {
    if (!runId) return;
    fetchRunResults(orch, runId).then(setResults).catch(() => {});
  }, [runId, orch]);

  if (!runId || !results) {
    return (
      <div className="container mx-auto py-12 text-center text-muted-foreground">
        Loading…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold">
        Cook <span className="text-emerald-600">{results.dish_name}</span> at home
        <span className="ml-2 text-base font-normal text-muted-foreground">
          ({results.recipes.length} variation
          {results.recipes.length === 1 ? "" : "s"})
        </span>
      </h1>
      {results.recipes.length === 0 ? (
        <p className="text-muted-foreground">
          No recipe variations were generated for this dish.
        </p>
      ) : (
        <div className="space-y-6">
          {results.recipes.map((r) => (
            <RecipeCard key={r.kind} recipe={r} runId={runId} />
          ))}
        </div>
      )}
    </div>
  );
}
