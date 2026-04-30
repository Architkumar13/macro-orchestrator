"use client";
import { X } from "lucide-react";
import { useEffect, useState } from "react";
import toast from "react-hot-toast";

import { useApi } from "@/lib/api";
import {
  checkoutFood,
  checkoutGrocery,
  getFoodCart,
  getGroceryCart,
  removeFoodLine,
  removeGroceryLine,
} from "@/lib/api/carts";
import type { FoodCart, GroceryCart } from "@/lib/schemas";

type CartKind = "food" | "grocery";

interface Props {
  kind: CartKind;
  open: boolean;
  onClose: () => void;
}

/**
 * Side-drawer for one cart kind. Loads on open, lets the user remove
 * lines, and triggers checkout (which clears the cart and surfaces an
 * `awaiting_hitl` SSE event handled elsewhere by HITLApprovalCard).
 */
export function CartDrawer({ kind, open, onClose }: Props) {
  const api = useApi();
  const [cart, setCart] = useState<FoodCart | GroceryCart | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    (async () => {
      try {
        setCart(
          kind === "food"
            ? await getFoodCart(api.orch)
            : await getGroceryCart(api.orch),
        );
      } catch (err) {
        toast.error(err instanceof Error ? err.message : "Cart load failed");
      }
    })();
  }, [open, kind, api.orch]);

  if (!open) return null;

  const isFood = kind === "food";
  const food = isFood ? (cart as FoodCart | null) : null;

  const onCheckout = async () => {
    setBusy(true);
    try {
      if (isFood) {
        await checkoutFood(api.orch);
      } else {
        await checkoutGrocery(api.orch);
      }
      toast.success("Submitted for approval");
      onClose();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Checkout failed");
    } finally {
      setBusy(false);
    }
  };

  const removeLine = async (lineKey: string) => {
    try {
      const updated = isFood
        ? await removeFoodLine(api.orch, { item_id: lineKey })
        : await removeGroceryLine(api.orch, { sku_id: lineKey });
      setCart(updated);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Remove failed");
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex">
      <button
        className="flex-1 bg-black/40"
        onClick={onClose}
        aria-label="Close cart drawer"
      />
      <div className="flex w-96 flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b p-4">
          <h2 className="text-lg font-semibold">
            {isFood ? "Food Cart" : "Grocery Cart"}
          </h2>
          <button onClick={onClose} aria-label="Close">
            <X className="h-5 w-5" />
          </button>
        </div>
        {isFood && food?.restaurant_id && (
          <div className="border-b bg-amber-50 px-4 py-2 text-xs text-amber-900">
            All items must be from the same restaurant.
          </div>
        )}
        <div className="flex-1 overflow-y-auto p-4">
          {!cart ? (
            <p className="text-sm text-muted-foreground">Loading…</p>
          ) : cart.lines.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Your cart is empty.
            </p>
          ) : (
            <div className="space-y-3">
              {cart.lines.map((l, i) => {
                const key = "item_id" in l ? l.item_id : l.sku_id;
                return (
                  <div
                    key={`${key}-${i}`}
                    className="flex items-center justify-between gap-2 rounded-md border p-2"
                  >
                    <div className="flex-1">
                      <p className="text-sm font-medium">{l.name}</p>
                      <p className="text-xs text-muted-foreground">
                        qty {l.qty} · ₹{l.price_inr * l.qty}
                      </p>
                    </div>
                    <button
                      onClick={() => removeLine(key)}
                      className="text-xs text-red-600 hover:underline"
                    >
                      Remove
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
        {cart && cart.lines.length > 0 && (
          <div className="border-t p-4">
            <div className="mb-2 flex justify-between font-medium">
              <span>Total</span>
              <span>₹{cart.total_inr}</span>
            </div>
            <button
              onClick={onCheckout}
              disabled={busy}
              className="w-full rounded-md bg-orange-500 py-2 font-medium text-white disabled:opacity-50"
            >
              {busy ? "Submitting…" : "Checkout"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
