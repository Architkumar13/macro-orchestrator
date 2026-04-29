import hashlib

from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider


class IngredientExtractor:
    def __init__(self, *, llm: LLMProvider, runs_repo: RunsRepo) -> None:
        self._llm = llm
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        image_bytes = state["image_bytes"]
        sha = hashlib.sha256(image_bytes).hexdigest()
        ingredients = await self._llm.extract_ingredients(image_bytes)
        if not ingredients:
            return {
                **state,
                "image_sha256": sha,
                "extracted_ingredients": [],
                "error": "no_ingredients_extracted",
            }
        # Drop image_bytes from state going forward -- we don't persist them.
        new_state: OrchestratorState = {**state}
        del new_state["image_bytes"]
        new_state["image_sha256"] = sha
        new_state["extracted_ingredients"] = ingredients
        await self._runs.snapshot(
            state["run_id"],
            node="IngredientExtractor",
            state={
                "image_sha256": sha,
                "ingredients": [i.model_dump() for i in ingredients],
            },
        )
        return new_state
