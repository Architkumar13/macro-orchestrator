from typing import Any

from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider

CHOICE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "chosen_index": {"type": "integer"},
        "rationale": {"type": "string"},
    },
    "required": ["chosen_index", "rationale"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = (
    "You are a dietitian-shopper. Pick the meal that best fits the user's "
    "remaining macros with highest protein-density and lowest calorie "
    "overshoot. Output JSON."
)


def _parse_choice(chosen: dict[str, Any]) -> int:
    try:
        return int(chosen["chosen_index"])
    except (KeyError, TypeError, ValueError):
        return 0


def _format_meal_line(i: int, m: MealCandidate) -> str:
    protein = (
        m.estimated_protein_g
        if m.estimated_protein_g is not None
        else "unknown"
    )
    cal = (
        m.estimated_calories
        if m.estimated_calories is not None
        else "unknown"
    )
    return (
        f"[{i}] {m.restaurant_name} -- {m.item.name} "
        f"(INR {m.item.price_inr}, ~{protein}g protein, ~{cal} cal): "
        f"{m.item.description}"
    )


class Recommender:
    def __init__(
        self,
        *,
        llm: LLMProvider,
        proposed_repo: ProposedOrdersRepo,
        runs_repo: RunsRepo,
    ) -> None:
        self._llm = llm
        self._proposed = proposed_repo
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        meals = state.get("validated_meals", [])
        if not meals:
            return {**state, "error": "no_meals_match"}

        prompt_meals = "\n".join(
            _format_meal_line(i, m) for i, m in enumerate(meals)
        )
        chosen = await self._llm.chat_json(
            system=SYSTEM_PROMPT, user=prompt_meals, schema=CHOICE_SCHEMA
        )
        idx = max(0, min(_parse_choice(chosen), len(meals) - 1))
        chosen_meal = meals[idx]

        proposed_id = await self._proposed.create(
            user_id=state["user_id"],
            run_id=state["run_id"],
            type_="food",
            items=[
                {
                    "restaurant_id": chosen_meal.restaurant_id,
                    "item_id": chosen_meal.item.id,
                    "qty": 1,
                    "price_inr": chosen_meal.item.price_inr,
                }
            ],
            total_inr=chosen_meal.item.price_inr,
            nutrition_summary={
                "protein_g": chosen_meal.estimated_protein_g or 0.0,
                "calories": chosen_meal.estimated_calories or 0.0,
            },
        )
        await self._runs.set_status(state["run_id"], "awaiting_hitl")
        return {
            **state,
            "recommended_meal": chosen_meal,
            "proposed_order_id": proposed_id,
            "hitl_status": "awaiting",
        }
