"""FastAPI dependency providers: repos, integrations, and clients.

Repo factories return a fresh repo bound to the singleton `get_db()` handle.
Integration providers (nutrition_estimator, resend_client) are `lru_cache`d
because they hold heavyweight state (Jinja templates, LLM clients).
"""
from functools import lru_cache

from app.core.config import get_settings
from app.db.client import get_db
from app.db.repos.carts_repo import CartsRepo
from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo
from app.db.repos.nutrition_cache_repo import NutritionCacheRepo
from app.db.repos.orders_repo import OrdersRepo
from app.db.repos.pantry_repo import PantryRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.recipes_repo import RecipesRepo
from app.db.repos.restock_events_repo import RestockEventsRepo
from app.db.repos.runs_repo import RunsRepo
from app.db.repos.users_repo import UsersRepo
from app.integrations.inventory import InventoryClient
from app.integrations.nutrition import NutritionEstimator
from app.integrations.resend_client import ResendClient
from app.llm.factory import get_llm_provider
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient
from app.mcp.factory import get_mcp_client
from app.services.sku_resolver import SkuResolver


def carts_repo() -> CartsRepo:
    return CartsRepo(get_db())


def goals_repo() -> GoalsRepo:
    return GoalsRepo(get_db())


def intake_repo() -> IntakeRepo:
    return IntakeRepo(get_db())


def pantry_repo() -> PantryRepo:
    return PantryRepo(get_db())


def restock_repo() -> RestockEventsRepo:
    return RestockEventsRepo(get_db())


def runs_repo() -> RunsRepo:
    return RunsRepo(get_db())


def proposed_repo() -> ProposedOrdersRepo:
    return ProposedOrdersRepo(get_db())


def orders_repo() -> OrdersRepo:
    return OrdersRepo(get_db())


def users_repo() -> UsersRepo:
    return UsersRepo(get_db())


def nutrition_cache() -> NutritionCacheRepo:
    return NutritionCacheRepo(get_db())


@lru_cache
def nutrition_estimator() -> NutritionEstimator:
    return NutritionEstimator(llm=get_llm_provider(), cache=nutrition_cache())


@lru_cache
def resend_client() -> ResendClient:
    s = get_settings()
    return ResendClient(api_key=s.resend_api_key, from_email=s.resend_from_email)


def llm_provider(override: str | None = None) -> LLMProvider:
    return get_llm_provider(override=override)


def mcp_client() -> MCPCommerceClient:
    return get_mcp_client()


def recipes_repo() -> RecipesRepo:
    return RecipesRepo(get_db())


@lru_cache
def inventory_client() -> InventoryClient:
    s = get_settings()
    return InventoryClient(base_url=s.inventory_base_url)


def sku_resolver() -> SkuResolver:
    return SkuResolver(llm=get_llm_provider(), mcp=get_mcp_client())
