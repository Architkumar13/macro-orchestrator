from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.integrations.nutrition import NutritionEstimator

# Per-meal protein floor as a fraction of the user's *daily* goal — a single
# meal should contribute at least this much protein for it to be worth
# recommending. 15% catches modest meals (~24g for a 160g/day goal) while
# still filtering out side dishes / desserts.
PROTEIN_THRESHOLD_FRAC = 0.15


class NutritionValidator:
    def __init__(self, *, estimator: NutritionEstimator) -> None:
        self._estimator = estimator

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        goals = state["goals"]
        remaining = state["remaining_macros"]
        candidates: list[MealCandidate] = state.get("candidate_meals", [])
        validated: list[MealCandidate] = []
        protein_floor = goals.protein_g * PROTEIN_THRESHOLD_FRAC
        cal_ceiling = remaining.calories
        for c in candidates:
            try:
                nut = await self._estimator.estimate(c.item.description)
            except Exception:
                # Graceful degrade: keep the meal but flag unverified.
                validated.append(
                    c.model_copy(update={"nutrition_unverified": True})
                )
                continue
            if nut.protein_g >= protein_floor and nut.calories <= cal_ceiling:
                validated.append(
                    c.model_copy(
                        update={
                            "estimated_protein_g": nut.protein_g,
                            "estimated_calories": nut.calories,
                        }
                    )
                )
        return {**state, "validated_meals": validated}
