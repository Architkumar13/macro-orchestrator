from typing import Any

from app.db.repos.recipes_repo import RecipesRepo
from app.domain.types import RecipeBundle
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider

_RECIPE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "dish_name": {"type": "string"},
        "variations": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": [
                            "15_min_hack", "classic_ghar", "dhaba_style",
                            "macro_boost", "sattvik_jain", "pressure_cooker",
                        ],
                    },
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "time_min": {"type": "integer"},
                    "instructions": {"type": "array", "items": {"type": "string"}},
                    "ingredients": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "qty_value": {"type": "number"},
                                "qty_unit": {"type": "string"},
                            },
                            "required": ["name", "qty_value", "qty_unit"],
                        },
                    },
                    "macros": {
                        "type": "object",
                        "properties": {
                            "protein_g": {"type": "number"},
                            "calories": {"type": "number"},
                        },
                    },
                    "notes": {"type": "string"},
                },
                "required": [
                    "kind", "title", "summary", "time_min",
                    "instructions", "ingredients",
                ],
            },
        },
    },
    "required": ["dish_name", "variations"],
}

_SYSTEM_PROMPT = (
    "You are an Indian home-cooking expert. Given a dish name, emit 1–6 viable "
    "recipe variations. ALWAYS include a 'classic_ghar' variation. Only emit "
    "other kinds if they produce a meaningfully different recipe for this dish "
    "(e.g. don't emit 'pressure_cooker' for a salad, don't emit '15_min_hack' "
    "if the dish genuinely takes longer). Use canonical short ingredient names "
    "('tomato', 'onion', 'paneer') — not descriptive ones ('ripe red tomatoes')."
)


class RecipeGenerator:
    """Cache-then-LLM recipe variations for a dish.

    Cache hit returns the persisted RecipeBundle's variations directly.
    Cache miss calls chat_json with the strict schema, validates via RecipeBundle
    (which enforces the classic_ghar invariant), and writes through to the cache.
    """

    def __init__(self, *, llm: LLMProvider, cache: RecipesRepo) -> None:
        self._llm = llm
        self._cache = cache

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        dish = state["dish_name"]
        cached = await self._cache.get(dish)
        if cached is not None:
            return {**state, "recipes": cached.variations}
        raw = await self._llm.chat_json(
            system=_SYSTEM_PROMPT,
            user=f"Generate recipe variations for: {dish}",
            schema=_RECIPE_SCHEMA,
        )
        bundle = RecipeBundle(**raw)
        await self._cache.set(dish, bundle)
        return {**state, "recipes": bundle.variations}
