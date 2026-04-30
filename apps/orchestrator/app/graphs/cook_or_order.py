from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.db.repos.recipes_repo import RecipesRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.nodes.assembler import Assembler
from app.graphs.nodes.recipe_generator import RecipeGenerator
from app.graphs.nodes.restaurant_finder import RestaurantFinder
from app.graphs.nodes.vision import VisionNode
from app.graphs.state import OrchestratorState
from app.integrations.inventory import InventoryClient
from app.integrations.nutrition import NutritionEstimator
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


def build_cook_or_order_graph(
    *,
    llm: LLMProvider,
    mcp: MCPCommerceClient,
    recipes_repo: RecipesRepo,
    inventory: InventoryClient,
    nutrition: NutritionEstimator,
    runs_repo: RunsRepo,
    checkpointer: BaseCheckpointSaver[str] | None = None,
) -> CompiledStateGraph:
    """Compose the cook_or_order graph:

        vision ──┬─→ recipes ────┐
                 │               ├─→ assembler → END
                 └─→ restaurants ┘

    The two middle nodes (recipes, restaurants) run in parallel because both
    depend on `dish_name` from vision but are independent of each other.
    LangGraph fan-in joins them at `assembler`.
    """
    g = StateGraph(OrchestratorState)
    g.add_node("vision", VisionNode(llm=llm))
    g.add_node("recipe_generator", RecipeGenerator(llm=llm, cache=recipes_repo))
    g.add_node("restaurant_finder", RestaurantFinder(mcp=mcp))
    g.add_node(
        "assembler",
        Assembler(inventory=inventory, nutrition=nutrition, runs_repo=runs_repo),
    )

    g.set_entry_point("vision")
    g.add_edge("vision", "recipe_generator")
    g.add_edge("vision", "restaurant_finder")
    g.add_edge("recipe_generator", "assembler")
    g.add_edge("restaurant_finder", "assembler")
    g.add_edge("assembler", END)

    if checkpointer is not None:
        return g.compile(checkpointer=checkpointer)
    return g.compile()
