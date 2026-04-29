from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState


class CartBuilder:
    def __init__(
        self,
        *,
        proposed_repo: ProposedOrdersRepo,
        runs_repo: RunsRepo,
    ) -> None:
        self._proposed = proposed_repo
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        items = state.get("matched_skus", [])
        if not items:
            return {**state, "error": "no_skus_matched"}
        total: float = sum(i.price_inr * i.qty for i in items)
        proposed_id = await self._proposed.create(
            user_id=state["user_id"],
            run_id=state["run_id"],
            type_="instamart",
            items=[i.model_dump() for i in items],
            total_inr=total,
            nutrition_summary=None,
        )
        await self._runs.set_status(state["run_id"], "awaiting_hitl")
        return {
            **state,
            "proposed_order_id": proposed_id,
            "hitl_status": "awaiting",
        }
