"use client";
import { useState } from "react";
import toast from "react-hot-toast";

import { IngredientRow } from "@/components/IngredientRow";
import { useApi } from "@/lib/api";
import { addAllMissing } from "@/lib/api/carts";
import type { RecipeVariation } from "@/lib/schemas";

interface Props {
  recipe: RecipeVariation;
  recipeId: string;
  runId: string;
}

/**
 * Ingredients column glued to the right of a RecipeCard. "Add all missing"
 * bulk-resolves every non-in-pantry ingredient via SkuResolver in one call.
 */
export function IngredientsCard({ recipe, recipeId, runId }: Props) {
  const api = useApi();
  const [adding, setAdding] = useState(false);

  const missing = recipe.ingredients.filter((i) => !i.in_pantry);

  const onAddAll = async () => {
    setAdding(true);
    try {
      await addAllMissing(api.orch, {
        run_id: runId,
        recipe_kind: recipe.kind,
      });
      toast.success(`Added ${missing.length} items to grocery cart`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Bulk add failed");
    } finally {
      setAdding(false);
    }
  };

  return (
    <div className="flex h-full flex-col rounded-xl border bg-white p-4">
      <div className="flex items-center justify-between border-b pb-3">
        <h4 className="font-semibold">Ingredients</h4>
        <button
          onClick={onAddAll}
          disabled={adding || missing.length === 0}
          className="rounded-md bg-emerald-500 px-3 py-1 text-xs font-medium text-white disabled:opacity-50"
        >
          {adding
            ? "Adding…"
            : missing.length === 0
              ? "All in pantry"
              : `Add all ${missing.length} missing`}
        </button>
      </div>
      <div className="overflow-y-auto pt-2">
        {recipe.ingredients.map((ing, i) => (
          <IngredientRow
            key={`${ing.name}-${i}`}
            ingredient={ing}
            recipeId={recipeId}
          />
        ))}
      </div>
    </div>
  );
}
