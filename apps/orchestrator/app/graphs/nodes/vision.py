from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider


class VisionNode:
    """Single vision LLM call: image bytes -> dish name + raw ingredients.
    Replaces the legacy IngredientExtractor (which returned ingredients only)."""

    def __init__(self, *, llm: LLMProvider) -> None:
        self._llm = llm

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        image_bytes = state["image_bytes"]
        dish_name, ingredients = await self._llm.identify_dish_and_ingredients(image_bytes)
        return {**state, "dish_name": dish_name, "ingredients": ingredients}
