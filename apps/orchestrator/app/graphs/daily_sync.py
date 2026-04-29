from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.nodes.intake_assessor import IntakeAssessor
from app.graphs.nodes.meal_fetcher import MealFetcher
from app.graphs.nodes.nutrition_validator import NutritionValidator
from app.graphs.nodes.order_executor import OrderExecutor
from app.graphs.nodes.recommender import Recommender
from app.graphs.state import OrchestratorState
from app.integrations.nutrition import NutritionEstimator
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


def build_daily_sync_graph(
    *,
    mcp: MCPCommerceClient,
    llm: LLMProvider,
    estimator: NutritionEstimator,
    goals_repo: GoalsRepo,
    intake_repo: IntakeRepo,
    proposed_repo: ProposedOrdersRepo,
    runs_repo: RunsRepo,
    orders_repo: OrdersRepo,
    checkpointer: BaseCheckpointSaver[str] | None = None,
) -> CompiledStateGraph:
    g = StateGraph(OrchestratorState)
    g.add_node(
        "assessor",
        IntakeAssessor(goals_repo=goals_repo, intake_repo=intake_repo),
    )
    g.add_node("fetcher", MealFetcher(mcp=mcp))
    g.add_node("validator", NutritionValidator(estimator=estimator))
    g.add_node(
        "recommender",
        Recommender(llm=llm, proposed_repo=proposed_repo, runs_repo=runs_repo),
    )
    g.add_node(
        "executor",
        OrderExecutor(
            mcp=mcp,
            proposed_repo=proposed_repo,
            orders_repo=orders_repo,
            runs_repo=runs_repo,
        ),
    )
    g.set_entry_point("assessor")
    g.add_edge("assessor", "fetcher")
    g.add_edge("fetcher", "validator")
    g.add_edge("validator", "recommender")
    g.add_edge("recommender", "executor")
    g.add_edge("executor", END)
    return g.compile(
        checkpointer=checkpointer,
        interrupt_before=["executor"],
    )
