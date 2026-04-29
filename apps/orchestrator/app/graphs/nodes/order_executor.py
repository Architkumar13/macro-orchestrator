from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import OrderResult, ProposedCartItem
from app.graphs.state import OrchestratorState
from app.mcp.client import MCPCommerceClient


class OrderExecutor:
    def __init__(
        self,
        *,
        mcp: MCPCommerceClient,
        proposed_repo: ProposedOrdersRepo,
        orders_repo: OrdersRepo,
        runs_repo: RunsRepo,
    ) -> None:
        self._mcp = mcp
        self._proposed = proposed_repo
        self._orders = orders_repo
        self._runs = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        run_id = state["run_id"]
        if state.get("hitl_status") != "approved":
            await self._runs.set_status(run_id, "abandoned")
            return state

        proposed_id = state.get("proposed_order_id")
        if proposed_id is None:
            await self._runs.set_status(run_id, "failed")
            return {**state, "error": "proposed_missing"}

        proposed = await self._proposed.get(proposed_id)
        if proposed is None:
            await self._runs.set_status(run_id, "failed")
            return {**state, "error": "proposed_missing"}

        result: OrderResult
        if proposed["type"] == "food":
            item = proposed["items"][0]
            result = await self._mcp.place_food_order(
                restaurant_id=item["restaurant_id"],
                items=[{"item_id": item["item_id"], "qty": item["qty"]}],
            )
        else:
            items = [ProposedCartItem(**i) for i in proposed["items"]]
            result = await self._mcp.place_im_order(items)

        final_id = await self._orders.record(
            user_id=state["user_id"],
            run_id=run_id,
            mcp_response=result.model_dump(),
        )
        await self._runs.set_status(run_id, "completed")
        return {**state, "final_order_id": final_id}
