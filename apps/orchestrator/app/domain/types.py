from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class GoalsDoc(BaseModel):
    user_id: str
    protein_g: float
    calories_max: float
    carbs_g: float | None = None
    fat_g: float | None = None
    weekly_budget_inr: float | None = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class MacroSummary(BaseModel):
    protein_g: float = 0
    calories: float = 0
    carbs_g: float = 0
    fat_g: float = 0


class IntakeEntry(BaseModel):
    user_id: str
    date: str  # YYYY-MM-DD
    name: str
    qty_text: str
    source: Literal["free_text", "curated"]
    protein_g: float = 0
    calories: float = 0
    carbs_g: float = 0
    fat_g: float = 0
    logged_at: datetime = Field(default_factory=datetime.utcnow)


class Restaurant(BaseModel):
    id: str
    name: str
    cuisine: list[str]
    location: str
    rating: float
    delivery_eta_min: int


class MenuItem(BaseModel):
    id: str
    restaurant_id: str
    name: str
    description: str
    price_inr: float
    tags: list[str] = Field(default_factory=list)


class MealCandidate(BaseModel):
    restaurant_id: str
    restaurant_name: str
    item: MenuItem
    estimated_protein_g: float | None = None
    estimated_calories: float | None = None
    nutrition_unverified: bool = False


class IngredientItem(BaseModel):
    name: str
    qty_text: str
    confidence: float = 1.0


class Product(BaseModel):
    id: str
    name: str
    category: str
    brand: str | None = None
    unit: str
    price_inr: float
    thumbnail_url: str | None = None


class ProposedCartItem(BaseModel):
    sku_id: str
    name: str
    qty: int
    price_inr: float
    thumbnail_url: str | None = None


class ProposedOrder(BaseModel):
    id: str | None = None
    user_id: str
    run_id: str
    type: Literal["food", "instamart"]
    items: list[dict[str, Any]]
    total_inr: float
    nutrition_summary: MacroSummary | None = None
    status: Literal["pending_approval", "approved", "rejected"] = "pending_approval"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    decided_at: datetime | None = None


class OrderResult(BaseModel):
    order_id: str
    status: str
    placed_at: datetime
    raw: dict[str, Any]


class PantryItem(BaseModel):
    id: str
    user_id: str
    name: str
    current_qty: float
    unit: str
    threshold_qty: float
    last_updated: datetime


class LowStockEvent(BaseModel):
    user_id: str
    pantry_item_id: str
    name: str
    current_qty: float
    threshold_qty: float
    event_id: str
    fired_at: datetime


RecipeKind = Literal[
    "15_min_hack",
    "classic_ghar",
    "dhaba_style",
    "macro_boost",
    "sattvik_jain",
    "pressure_cooker",
]


class RecipeIngredient(BaseModel):
    name: str
    qty_value: float
    qty_unit: str
    in_pantry: bool = False


class RecipeVariation(BaseModel):
    kind: RecipeKind
    title: str
    summary: str
    time_min: int
    instructions: list[str]
    ingredients: list[RecipeIngredient]
    macros: MacroSummary | None = None
    notes: str | None = None


class RecipeBundle(BaseModel):
    dish_name: str
    variations: list[RecipeVariation]

    @field_validator("variations")
    @classmethod
    def must_include_classic_ghar(cls, v: list[RecipeVariation]) -> list[RecipeVariation]:
        # Defense-in-depth. The recipe_generator's LLM prompt is the primary
        # guarantee; this raises if the prompt is ever weakened or the LLM
        # returns an empty bundle (caller should catch and surface gracefully).
        if not any(r.kind == "classic_ghar" for r in v):
            raise ValueError("RecipeBundle must include a classic_ghar variation")
        return v


class FoodCartLine(BaseModel):
    item_id: str
    name: str
    qty: int
    price_inr: float


class FoodCart(BaseModel):
    # Single-restaurant invariant (when lines exist, restaurant_id is set
    # and matches every line) is enforced at the route layer, not here —
    # this model is a transport container.
    user_id: str
    restaurant_id: str | None
    lines: list[FoodCartLine]
    total_inr: float


class GroceryCartLine(BaseModel):
    sku_id: str
    name: str
    qty: int
    price_inr: float
    source_recipe_id: str | None = None


class GroceryCart(BaseModel):
    user_id: str
    lines: list[GroceryCartLine]
    total_inr: float
