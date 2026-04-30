"use client";
import { Check, Minus, Plus } from "lucide-react";
import { useState } from "react";
import toast from "react-hot-toast";

import { useApi } from "@/lib/api";
import { addGroceryLine, removeGroceryLine } from "@/lib/api/carts";
import type { RecipeIngredient } from "@/lib/schemas";

interface Props {
  ingredient: RecipeIngredient;
  recipeId: string;
}

/**
 * Single ingredient row with +/- buttons that mutate the user's grocery
 * cart via `addGroceryLine` / `removeGroceryLine` (which use SkuResolver
 * server-side). Rows for ingredients flagged `in_pantry` show a badge and
 * skip the +/- controls.
 */
export function IngredientRow({ ingredient, recipeId }: Props) {
  const api = useApi();
  const [count, setCount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [skuId, setSkuId] = useState<string | null>(null);

  if (ingredient.in_pantry) {
    return (
      <div className="flex items-center justify-between gap-3 py-2">
        <div className="flex-1">
          <span className="text-sm">{ingredient.name}</span>
          <span className="ml-2 text-xs text-muted-foreground">
            {ingredient.qty_value} {ingredient.qty_unit}
          </span>
        </div>
        <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-1 text-xs text-emerald-700">
          <Check className="h-3 w-3" /> in pantry
        </span>
      </div>
    );
  }

  const inc = async () => {
    setBusy(true);
    try {
      const cart = await addGroceryLine(api.orch, {
        ingredient_text: ingredient.name,
        qty_value: ingredient.qty_value,
        qty_unit: ingredient.qty_unit,
        source_recipe_id: recipeId,
      });
      const line = cart.lines.find((l) =>
        l.name.toLowerCase().includes(ingredient.name.toLowerCase()),
      );
      if (line) {
        setSkuId(line.sku_id);
        setCount(line.qty);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Add failed";
      if (msg.includes("no SKU matches")) {
        toast.error(`No SKU found for ${ingredient.name}`);
      } else {
        toast.error(msg);
      }
    } finally {
      setBusy(false);
    }
  };

  const dec = async () => {
    if (!skuId || count === 0) return;
    setBusy(true);
    try {
      await removeGroceryLine(api.orch, { sku_id: skuId, qty: 1 });
      setCount((c) => Math.max(0, c - 1));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex items-center justify-between gap-3 py-2">
      <div className="flex-1">
        <span className="text-sm">{ingredient.name}</span>
        <span className="ml-2 text-xs text-muted-foreground">
          {ingredient.qty_value} {ingredient.qty_unit}
        </span>
      </div>
      <div className="flex items-center gap-1">
        <button
          onClick={dec}
          disabled={busy || count === 0}
          className="rounded-md border p-1 disabled:opacity-30"
          aria-label="Remove one"
        >
          <Minus className="h-3 w-3" />
        </button>
        <span
          className={`min-w-[1.5rem] text-center text-sm ${
            count > 0 ? "font-semibold text-emerald-600" : ""
          }`}
        >
          {count}
        </span>
        <button
          onClick={inc}
          disabled={busy}
          className="rounded-md border p-1 disabled:opacity-30"
          aria-label="Add one"
        >
          <Plus className="h-3 w-3" />
        </button>
      </div>
    </div>
  );
}
