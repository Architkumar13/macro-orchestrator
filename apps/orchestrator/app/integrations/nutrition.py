import hashlib
from dataclasses import dataclass
from typing import Any

from app.db.repos.nutrition_cache_repo import NutritionCacheRepo
from app.llm.provider import LLMProvider


@dataclass
class NutritionResult:
    protein_g: float
    calories: float
    carbs_g: float
    fat_g: float
    raw: dict[str, Any]


SYSTEM_PROMPT = (
    "You are a nutrition expert. Given a free-text description of a meal "
    "(quantity included), estimate the macronutrient content. "
    "For Indian dishes use traditional preparation as the default. "
    "Output JSON with non-negative numbers only."
)

NUTRITION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "protein_g": {"type": "number"},
        "calories": {"type": "number"},
        "carbs_g": {"type": "number"},
        "fat_g": {"type": "number"},
    },
    "required": ["protein_g", "calories", "carbs_g", "fat_g"],
    "additionalProperties": False,
}

_MACRO_KEYS = ("protein_g", "calories", "carbs_g", "fat_g")


class NutritionEstimator:
    """LLM-based macro estimator with Mongo-backed 24h cache.

    Why no third-party nutrition API: Edamam, Nutritionix, Spoonacular all combine
    restrictive free tiers, ToS prohibitions on automated/agentic use, and US-centric
    food databases that handle Indian dishes poorly. Using the LLM we already pay for
    is cheaper, less fragile, and has better Indian food coverage.
    """

    def __init__(self, *, llm: LLMProvider, cache: NutritionCacheRepo) -> None:
        self._llm = llm
        self._cache = cache

    @staticmethod
    def _hash(query: str) -> str:
        return hashlib.sha256(query.lower().strip().encode()).hexdigest()

    async def estimate(self, query: str) -> NutritionResult:
        h = self._hash(query)
        cached = await self._cache.get(h)
        if cached is not None:
            return self._to_result(cached)
        raw = await self._llm.chat_json(
            system=SYSTEM_PROMPT,
            user=query,
            schema=NUTRITION_SCHEMA,
        )
        clamped: dict[str, Any] = {
            k: max(0.0, float(raw.get(k, 0))) for k in _MACRO_KEYS
        }
        await self._cache.set(h, clamped)
        return self._to_result(clamped)

    @staticmethod
    def _to_result(raw: dict[str, Any]) -> NutritionResult:
        return NutritionResult(
            protein_g=float(raw.get("protein_g", 0)),
            calories=float(raw.get("calories", 0)),
            carbs_g=float(raw.get("carbs_g", 0)),
            fat_g=float(raw.get("fat_g", 0)),
            raw=raw,
        )
