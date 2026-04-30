"use client";
import { useState } from "react";
import toast from "react-hot-toast";

import { useApi } from "@/lib/api";
import { addFoodLine } from "@/lib/api/carts";
import type { RestaurantCandidate } from "@/lib/schemas";

interface Props {
  restaurant: RestaurantCandidate;
  runId: string;
  onAdded?: () => void;
}

/**
 * Single restaurant tile on /sync/[runId]/order. "Add to cart" hits the
 * food cart route; if the user already has another restaurant's items, the
 * 409 surface offers a "Clear & switch" action (force_clear=true).
 */
export function RestaurantCard({ restaurant, runId, onAdded }: Props) {
  const api = useApi();
  const [adding, setAdding] = useState(false);
  const [conflict, setConflict] = useState<string | null>(null);

  const add = async (force_clear = false) => {
    setAdding(true);
    try {
      await addFoodLine(api.orch, {
        run_id: runId,
        restaurant_id: restaurant.restaurant_id,
        item_id: restaurant.item.id,
        qty: 1,
        force_clear,
      });
      setConflict(null);
      onAdded?.();
      toast.success(`Added ${restaurant.item.name}`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Add failed";
      // The orch helper throws Error(`${status} ${statusText}: ${body}`).
      // Detect the conflict shape from the body.
      if (msg.includes("different_restaurant")) {
        setConflict(restaurant.restaurant_id);
      } else if (msg.includes("cart_total_exceeded")) {
        toast.error("Cart total would exceed ₹1000.");
      } else {
        toast.error(msg);
      }
    } finally {
      setAdding(false);
    }
  };

  const showMacros =
    restaurant.estimated_protein_g != null &&
    restaurant.estimated_calories != null;

  return (
    <div className="flex flex-col gap-3 rounded-xl border p-4">
      <div>
        <h3 className="font-semibold">{restaurant.restaurant_name}</h3>
        <p className="text-sm text-muted-foreground">{restaurant.item.name}</p>
      </div>
      {showMacros && (
        <div className="flex gap-2 text-xs">
          <span className="rounded-full bg-emerald-50 px-2 py-1 text-emerald-700">
            {restaurant.estimated_protein_g}g protein
          </span>
          <span className="rounded-full bg-orange-50 px-2 py-1 text-orange-700">
            {restaurant.estimated_calories} kcal
          </span>
        </div>
      )}
      <div className="flex items-center justify-between">
        <span className="font-medium">₹{restaurant.item.price_inr}</span>
        <button
          onClick={() => add(false)}
          disabled={adding}
          className="rounded-md bg-orange-500 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
        >
          {adding ? "Adding…" : "Add to cart"}
        </button>
      </div>
      {conflict && (
        <div className="rounded-md bg-amber-50 p-2 text-xs text-amber-900">
          Your cart has items from another restaurant.{" "}
          <button
            onClick={() => add(true)}
            className="font-medium underline"
            disabled={adding}
          >
            Clear cart and add this
          </button>
        </div>
      )}
    </div>
  );
}
