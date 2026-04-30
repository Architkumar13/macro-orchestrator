"use client";
import { ChevronDown, ChevronRight, Clock } from "lucide-react";
import { useState } from "react";

import { IngredientsCard } from "@/components/IngredientsCard";
import type { RecipeKind, RecipeVariation } from "@/lib/schemas";

interface Props {
  recipe: RecipeVariation;
  runId: string;
}

const KIND_ACCENT: Record<RecipeKind, string> = {
  "15_min_hack": "bg-yellow-50 text-yellow-900",
  classic_ghar: "bg-orange-50 text-orange-900",
  dhaba_style: "bg-red-50 text-red-900",
  macro_boost: "bg-emerald-50 text-emerald-900",
  sattvik_jain: "bg-purple-50 text-purple-900",
  pressure_cooker: "bg-blue-50 text-blue-900",
};

const KIND_LABEL: Record<RecipeKind, string> = {
  "15_min_hack": "15-min hack",
  classic_ghar: "classic ghar",
  dhaba_style: "dhaba style",
  macro_boost: "macro boost",
  sattvik_jain: "sattvik · jain",
  pressure_cooker: "pressure cooker",
};

/**
 * Recipe + ingredients pair. The recipe summary is collapsed by default;
 * expanding shows the full instruction list. The IngredientsCard sits
 * glued to the right side and stays in step (its row count is fixed by
 * the LLM-emitted ingredients[] from the recipe_generator).
 */
export function RecipeCard({ recipe, runId }: Props) {
  const [expanded, setExpanded] = useState(false);
  const recipeId = `${runId}::${recipe.kind}`;

  return (
    <div className="grid gap-4 md:grid-cols-[3fr_2fr]">
      <div className="rounded-xl border bg-white p-4">
        <button
          onClick={() => setExpanded((e) => !e)}
          className="flex w-full items-start gap-2 text-left"
        >
          {expanded ? (
            <ChevronDown className="mt-1 h-4 w-4" />
          ) : (
            <ChevronRight className="mt-1 h-4 w-4" />
          )}
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-semibold">{recipe.title}</h3>
              <span
                className={`rounded-full px-2 py-0.5 text-xs ${KIND_ACCENT[recipe.kind]}`}
              >
                {KIND_LABEL[recipe.kind]}
              </span>
              <span className="ml-auto flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" /> {recipe.time_min} min
              </span>
            </div>
            <p className="mt-2 text-sm text-muted-foreground">
              {recipe.summary}
            </p>
            {recipe.macros && (
              <div className="mt-2 flex gap-2 text-xs">
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-emerald-700">
                  {recipe.macros.protein_g}g protein
                </span>
                <span className="rounded-full bg-orange-50 px-2 py-0.5 text-orange-700">
                  {recipe.macros.calories} kcal
                </span>
              </div>
            )}
          </div>
        </button>
        {expanded && (
          <ol className="mt-4 list-decimal space-y-2 pl-6 text-sm">
            {recipe.instructions.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
        )}
      </div>
      <IngredientsCard recipe={recipe} recipeId={recipeId} runId={runId} />
    </div>
  );
}
