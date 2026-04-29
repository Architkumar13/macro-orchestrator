import { z } from "zod";

export const Goals = z.object({
  protein_g: z.number().positive(),
  calories_max: z.number().positive(),
  carbs_g: z.number().nullable().optional(),
  fat_g: z.number().nullable().optional(),
  weekly_budget_inr: z.number().nullable().optional(),
});
export type Goals = z.infer<typeof Goals>;

export const MacroSummary = z.object({
  protein_g: z.number(),
  calories: z.number(),
  carbs_g: z.number(),
  fat_g: z.number(),
});
export type MacroSummary = z.infer<typeof MacroSummary>;

export const IntakeEntry = z.object({
  user_id: z.string(),
  date: z.string(),
  name: z.string(),
  qty_text: z.string(),
  source: z.enum(["free_text", "curated"]),
  protein_g: z.number(),
  calories: z.number(),
  carbs_g: z.number(),
  fat_g: z.number(),
  logged_at: z.string().optional(),
});
export type IntakeEntry = z.infer<typeof IntakeEntry>;

export const PantryItem = z.object({
  id: z.string(),
  user_id: z.string(),
  name: z.string(),
  current_qty: z.number(),
  unit: z.string(),
  threshold_qty: z.number(),
  last_updated: z.string().optional(),
});
export type PantryItem = z.infer<typeof PantryItem>;

export const ProposedOrderItem = z.object({
  sku_id: z.string().optional(),
  item_id: z.string().optional(),
  restaurant_id: z.string().optional(),
  name: z.string().optional(),
  qty: z.number(),
  price_inr: z.number(),
  thumbnail_url: z.string().nullable().optional(),
});
export type ProposedOrderItem = z.infer<typeof ProposedOrderItem>;

export const SSEEvent = z.discriminatedUnion("type", [
  z.object({ type: z.literal("node"), node: z.string(), status: z.string() }),
  z.object({ type: z.literal("awaiting_hitl"), proposed_order_id: z.string() }),
  z.object({
    type: z.literal("done"),
    final_order_id: z.string().optional(),
    status: z.string().optional(),
  }),
  z.object({ type: z.literal("error"), message: z.string() }),
  z.object({
    type: z.literal("low_stock"),
    name: z.string(),
    current_qty: z.number(),
    threshold_qty: z.number(),
  }),
]);
export type SSEEvent = z.infer<typeof SSEEvent>;
