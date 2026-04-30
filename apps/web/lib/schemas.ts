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
  z.object({
    type: z.literal("cooking_state"),
    node: z.string(),
    label: z.string(),
    step: z.number().int(),
    of: z.number().int(),
  }),
  z.object({ type: z.literal("awaiting_hitl"), proposed_order_id: z.string() }),
  z.object({
    type: z.literal("done"),
    final_order_id: z.string().optional(),
    status: z.string().optional(),
  }),
  z.object({ type: z.literal("ready") }),
  z.object({ type: z.literal("error"), message: z.string() }),
  z.object({
    type: z.literal("low_stock"),
    name: z.string(),
    current_qty: z.number(),
    threshold_qty: z.number(),
  }),
]);
export type SSEEvent = z.infer<typeof SSEEvent>;

// ── cook-or-order: recipes + restaurants + carts ─────────────────────────

export const RecipeKindSchema = z.enum([
  "15_min_hack",
  "classic_ghar",
  "dhaba_style",
  "macro_boost",
  "sattvik_jain",
  "pressure_cooker",
]);
export type RecipeKind = z.infer<typeof RecipeKindSchema>;

export const RecipeIngredientSchema = z.object({
  name: z.string(),
  qty_value: z.number(),
  qty_unit: z.string(),
  in_pantry: z.boolean().default(false),
});
export type RecipeIngredient = z.infer<typeof RecipeIngredientSchema>;

export const RecipeVariationSchema = z.object({
  kind: RecipeKindSchema,
  title: z.string(),
  summary: z.string(),
  time_min: z.number().int(),
  instructions: z.array(z.string()),
  ingredients: z.array(RecipeIngredientSchema),
  macros: z
    .object({ protein_g: z.number(), calories: z.number() })
    .nullable()
    .optional(),
  notes: z.string().nullable().optional(),
});
export type RecipeVariation = z.infer<typeof RecipeVariationSchema>;

export const RestaurantCandidateSchema = z.object({
  restaurant_id: z.string(),
  restaurant_name: z.string(),
  item: z.object({
    id: z.string(),
    restaurant_id: z.string(),
    name: z.string(),
    description: z.string(),
    price_inr: z.number(),
  }),
  estimated_protein_g: z.number().nullable().optional(),
  estimated_calories: z.number().nullable().optional(),
  nutrition_unverified: z.boolean().optional(),
});
export type RestaurantCandidate = z.infer<typeof RestaurantCandidateSchema>;

export const RunResultsSchema = z.object({
  dish_name: z.string(),
  restaurants: z.array(RestaurantCandidateSchema),
  recipes: z.array(RecipeVariationSchema),
});
export type RunResults = z.infer<typeof RunResultsSchema>;

export const FoodCartLineSchema = z.object({
  item_id: z.string(),
  name: z.string(),
  qty: z.number().int(),
  price_inr: z.number(),
});
export type FoodCartLine = z.infer<typeof FoodCartLineSchema>;

export const FoodCartSchema = z.object({
  user_id: z.string(),
  restaurant_id: z.string().nullable(),
  lines: z.array(FoodCartLineSchema),
  total_inr: z.number(),
});
export type FoodCart = z.infer<typeof FoodCartSchema>;

export const GroceryCartLineSchema = z.object({
  sku_id: z.string(),
  name: z.string(),
  qty: z.number().int(),
  price_inr: z.number(),
  source_recipe_id: z.string().nullable().optional(),
});
export type GroceryCartLine = z.infer<typeof GroceryCartLineSchema>;

export const GroceryCartSchema = z.object({
  user_id: z.string(),
  lines: z.array(GroceryCartLineSchema),
  total_inr: z.number(),
});
export type GroceryCart = z.infer<typeof GroceryCartSchema>;

export const MacrosRemainingSchema = z.object({
  remaining_calories: z.number(),
  remaining_protein_g: z.number(),
});
export type MacrosRemaining = z.infer<typeof MacrosRemainingSchema>;
