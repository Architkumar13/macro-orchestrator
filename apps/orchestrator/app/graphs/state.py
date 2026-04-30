from typing import Literal, TypedDict

from app.domain.types import (
    GoalsDoc,
    IngredientItem,
    MacroSummary,
    MealCandidate,
    ProposedCartItem,
    RecipeVariation,
)


class OrchestratorState(TypedDict, total=False):
    # identity
    run_id: str
    user_id: str
    clerk_jwt: str
    graph_type: Literal["daily_sync", "image_to_cart", "cook_or_order"]

    # daily_sync
    goals: GoalsDoc
    consumed_today: MacroSummary
    remaining_macros: MacroSummary
    candidate_meals: list[MealCandidate]
    validated_meals: list[MealCandidate]
    recommended_meal: MealCandidate | None

    # image_to_cart
    image_sha256: str
    image_bytes: bytes
    extracted_ingredients: list[IngredientItem]
    matched_skus: list[ProposedCartItem]

    # cook_or_order results
    dish_name: str
    ingredients: list[IngredientItem]
    recipes: list[RecipeVariation]
    order_candidates: list[MealCandidate]

    # shared tail
    proposed_order_id: str | None
    hitl_status: Literal["awaiting", "approved", "rejected"] | None
    final_order_id: str | None
    error: str | None
