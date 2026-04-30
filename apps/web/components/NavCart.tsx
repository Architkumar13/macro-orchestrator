"use client";
import { ShoppingBag, Utensils } from "lucide-react";
import { useEffect, useState } from "react";

import { CartDrawer } from "@/components/CartDrawer";
import { useApi } from "@/lib/api";
import { getFoodCart, getGroceryCart } from "@/lib/api/carts";
import { useUserSSE } from "@/lib/useUserSSE";

type CartKind = "food" | "grocery";

interface Props {
  kind: CartKind;
}

/**
 * Navbar cart icon with live badge count. The count is seeded by a one-shot
 * GET on mount and then driven by `cart_updated` events on the user-channel
 * SSE (so adds/removes from anywhere in the app reflect without a refresh).
 */
export function NavCart({ kind }: Props) {
  const api = useApi();
  const [count, setCount] = useState(0);
  const [open, setOpen] = useState(false);

  const orch = api.orch;
  useEffect(() => {
    (async () => {
      try {
        const cart =
          kind === "food"
            ? await getFoodCart(orch)
            : await getGroceryCart(orch);
        setCount(cart.lines.reduce((s, l) => s + l.qty, 0));
      } catch {
        /* unauthenticated or backend down — leave at 0 */
      }
    })();
  }, [kind, orch]);

  useUserSSE((event) => {
    if (event.type === "cart_updated" && event.cart_kind === kind) {
      setCount(event.count);
    } else if (event.type === "order_placed" && event.kind === kind) {
      setCount(0);
    }
  });

  const Icon = kind === "food" ? Utensils : ShoppingBag;
  const label = kind === "food" ? "Food cart" : "Grocery cart";

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="relative p-2 text-muted-foreground hover:text-foreground"
        aria-label={label}
      >
        <Icon className="h-5 w-5" />
        {count > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-medium text-white">
            {count}
          </span>
        )}
      </button>
      <CartDrawer kind={kind} open={open} onClose={() => setOpen(false)} />
    </>
  );
}
