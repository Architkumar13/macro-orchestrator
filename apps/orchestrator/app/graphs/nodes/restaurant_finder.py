from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.mcp.client import MCPCommerceClient


class RestaurantFinder:
    """Searches restaurants matching the identified dish_name and emits
    MealCandidate rows (one per restaurant, top-N) for the order panel."""

    def __init__(self, *, mcp: MCPCommerceClient, max_restaurants: int = 5) -> None:
        self._mcp = mcp
        self._n = max_restaurants

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        dish = state["dish_name"]
        restaurants = await self._mcp.search_restaurants(
            location="Vashi, Navi Mumbai", query=dish
        )
        candidates: list[MealCandidate] = []
        for r in restaurants[: self._n]:
            menu = await self._mcp.list_menu(r.id)
            # Prefer a menu item whose name contains the dish substring (case-insensitive).
            match = next(
                (m for m in menu if dish.lower() in m.name.lower()),
                None,
            )
            if match is None and menu:
                match = menu[0]  # fallback: first item on the menu
            if match is not None:
                candidates.append(
                    MealCandidate(
                        restaurant_id=r.id,
                        restaurant_name=r.name,
                        item=match,
                    )
                )
        return {**state, "order_candidates": candidates}
