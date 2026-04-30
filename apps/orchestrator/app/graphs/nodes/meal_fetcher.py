from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.mcp.client import MCPCommerceClient


class MealFetcher:
    def __init__(
        self,
        *,
        mcp: MCPCommerceClient,
        max_restaurants: int = 3,
        query: str = "protein",
    ) -> None:
        self._mcp = mcp
        self._n = max_restaurants
        self._query = query

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        # NB: the MCP fixture treats `query` as a substring match against
        # name/cuisine/description. The default "protein" matches our fitness-
        # oriented mock places; override `query` for image-flow runs.
        restaurants = await self._mcp.search_restaurants(
            location="Vashi, Navi Mumbai", query=self._query
        )
        candidates: list[MealCandidate] = []
        for r in restaurants[: self._n]:
            menu = await self._mcp.list_menu(r.id)
            for item in menu:
                candidates.append(
                    MealCandidate(
                        restaurant_id=r.id,
                        restaurant_name=r.name,
                        item=item,
                    )
                )
        # Dedupe one item per restaurant — the recommender ranks the survivors.
        seen: set[str] = set()
        deduped: list[MealCandidate] = []
        for c in candidates:
            if c.restaurant_id in seen:
                continue
            seen.add(c.restaurant_id)
            deduped.append(c)
        return {**state, "candidate_meals": deduped}
