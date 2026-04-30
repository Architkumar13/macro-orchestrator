from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState
from app.integrations.inventory import InventoryClient
from app.integrations.nutrition import NutritionEstimator


class Assembler:
    """Final node of cook_or_order: cross-references each recipe ingredient
    against the user's pantry, estimates macros for each restaurant candidate
    via the existing NutritionEstimator, and persists the run results."""

    def __init__(
        self,
        *,
        inventory: InventoryClient,
        nutrition: NutritionEstimator,
        runs_repo: RunsRepo,
    ) -> None:
        self._inventory = inventory
        self._nutrition = nutrition
        self._runs_repo = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        user_id = state["user_id"]
        run_id = state["run_id"]
        clerk_jwt = state["clerk_jwt"]

        pantry = await self._inventory.list_pantry(user_id=user_id, clerk_jwt=clerk_jwt)
        pantry_names = {p.name.strip().lower() for p in pantry if p.qty > 0}

        for recipe in state.get("recipes", []):
            for ing in recipe.ingredients:
                ing.in_pantry = ing.name.strip().lower() in pantry_names

        candidates = state.get("order_candidates", [])
        for c in candidates:
            try:
                est = await self._nutrition.estimate(c.item.description)
                c.estimated_protein_g = est.protein_g
                c.estimated_calories = est.calories
            except Exception:  # noqa: BLE001
                # Graceful: leave estimates as None; UI hides the macro badge.
                pass

        await self._runs_repo.set_results(
            run_id=run_id,
            results={
                "dish_name": state.get("dish_name"),
                "restaurants": [c.model_dump() for c in candidates],
                "recipes": [r.model_dump() for r in state.get("recipes", [])],
            },
        )
        return state
