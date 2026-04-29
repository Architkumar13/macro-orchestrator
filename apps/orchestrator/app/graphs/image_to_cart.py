from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.nodes.cart_builder import CartBuilder
from app.graphs.nodes.ingredient_extractor import IngredientExtractor
from app.graphs.nodes.order_executor import OrderExecutor
from app.graphs.nodes.procurement_agent import ProcurementAgent
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


def build_image_to_cart_graph(
    *,
    mcp: MCPCommerceClient,
    llm: LLMProvider,
    proposed_repo: ProposedOrdersRepo,
    runs_repo: RunsRepo,
    orders_repo: OrdersRepo,
    checkpointer: BaseCheckpointSaver[str] | None = None,
) -> CompiledStateGraph:
    g = StateGraph(OrchestratorState)
    g.add_node("extractor", IngredientExtractor(llm=llm, runs_repo=runs_repo))
    g.add_node("procurement", ProcurementAgent(mcp=mcp, llm=llm))
    g.add_node(
        "cart_builder",
        CartBuilder(proposed_repo=proposed_repo, runs_repo=runs_repo),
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
    g.set_entry_point("extractor")
    g.add_edge("extractor", "procurement")
    g.add_edge("procurement", "cart_builder")
    g.add_edge("cart_builder", "executor")
    g.add_edge("executor", END)
    return g.compile(
        checkpointer=checkpointer,
        interrupt_before=["executor"],
    )
