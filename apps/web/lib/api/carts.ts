import {
  FoodCartSchema,
  GroceryCartSchema,
  type FoodCart,
  type GroceryCart,
} from "@/lib/schemas";

type Fetcher = (path: string, init?: RequestInit) => Promise<unknown>;

const json = (body: unknown) => ({
  method: "POST",
  body: JSON.stringify(body),
});

// ── Food cart ────────────────────────────────────────────────────────────

export async function getFoodCart(orch: Fetcher): Promise<FoodCart> {
  return FoodCartSchema.parse(await orch("/api/v1/cart/food"));
}

export async function addFoodLine(
  orch: Fetcher,
  input: {
    run_id?: string;
    restaurant_id: string;
    item_id: string;
    qty: number;
    force_clear?: boolean;
  },
): Promise<FoodCart> {
  return FoodCartSchema.parse(await orch("/api/v1/cart/food/add", json(input)));
}

export async function removeFoodLine(
  orch: Fetcher,
  input: { item_id: string; qty?: number },
): Promise<FoodCart> {
  return FoodCartSchema.parse(
    await orch("/api/v1/cart/food/remove", json(input)),
  );
}

export async function checkoutFood(
  orch: Fetcher,
): Promise<{ proposed_order_id: string }> {
  return (await orch("/api/v1/cart/food/checkout", json({}))) as {
    proposed_order_id: string;
  };
}

// ── Grocery cart ─────────────────────────────────────────────────────────

export async function getGroceryCart(orch: Fetcher): Promise<GroceryCart> {
  return GroceryCartSchema.parse(await orch("/api/v1/cart/grocery"));
}

export async function addGroceryLine(
  orch: Fetcher,
  input: {
    ingredient_text: string;
    qty_value: number;
    qty_unit: string;
    source_recipe_id?: string;
  },
): Promise<GroceryCart> {
  return GroceryCartSchema.parse(
    await orch("/api/v1/cart/grocery/add", json(input)),
  );
}

export async function removeGroceryLine(
  orch: Fetcher,
  input: { sku_id: string; qty?: number },
): Promise<GroceryCart> {
  return GroceryCartSchema.parse(
    await orch("/api/v1/cart/grocery/remove", json(input)),
  );
}

export async function addAllMissing(
  orch: Fetcher,
  input: { run_id: string; recipe_kind: string },
): Promise<GroceryCart> {
  return GroceryCartSchema.parse(
    await orch("/api/v1/cart/grocery/add-all-missing", json(input)),
  );
}

export async function checkoutGrocery(
  orch: Fetcher,
): Promise<{ proposed_order_id: string }> {
  return (await orch("/api/v1/cart/grocery/checkout", json({}))) as {
    proposed_order_id: string;
  };
}

// ── Approval (shared) ────────────────────────────────────────────────────

export async function approveProposedOrder(
  orch: Fetcher,
  proposedOrderId: string,
): Promise<{ status: string; order_id: string | null }> {
  return (await orch(
    `/api/v1/proposed-orders/${proposedOrderId}/approve`,
    json({}),
  )) as { status: string; order_id: string | null };
}
