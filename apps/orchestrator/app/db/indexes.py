from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel


async def ensure_indexes(db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
    await db.users.create_indexes([
        IndexModel([("clerk_user_id", ASCENDING)], unique=True),
    ])
    await db.goals.create_indexes([
        IndexModel([("user_id", ASCENDING)], unique=True),
    ])
    await db.intake_logs.create_indexes([
        IndexModel([("user_id", ASCENDING), ("date", ASCENDING)]),
    ])
    await db.pantry_items.create_indexes([
        IndexModel([("user_id", ASCENDING), ("name", ASCENDING)], unique=True),
    ])
    await db.consumption_events.create_indexes([
        IndexModel([("user_id", ASCENDING), ("occurred_at", DESCENDING)]),
    ])
    await db.restock_events.create_indexes([
        IndexModel([("webhook_event_id", ASCENDING)], unique=True),
    ])
    await db.orchestration_runs.create_indexes([
        IndexModel([("run_id", ASCENDING)], unique=True),
        IndexModel([("user_id", ASCENDING), ("status", ASCENDING)]),
        IndexModel([("user_id", ASCENDING), ("started_at", DESCENDING)]),
    ])
    await db.proposed_orders.create_indexes([
        IndexModel([("run_id", ASCENDING)]),
        IndexModel([("user_id", ASCENDING), ("status", ASCENDING)]),
    ])
    await db.orders.create_indexes([
        IndexModel([("user_id", ASCENDING), ("executed_at", DESCENDING)]),
    ])
    await db.nutrition_cache.create_indexes([
        IndexModel([("query_hash", ASCENDING)], unique=True),
        IndexModel([("fetched_at", ASCENDING)], expireAfterSeconds=86400),
    ])
    await db.recipe_cache.create_indexes([
        IndexModel([("created_at", ASCENDING)], expireAfterSeconds=86400, name="recipe_cache_ttl"),
    ])
    await db.food_carts.create_indexes([
        IndexModel([("user_id", ASCENDING)], unique=True, name="food_carts_user_id_unique"),
    ])
    await db.grocery_carts.create_indexes([
        IndexModel([("user_id", ASCENDING)], unique=True, name="grocery_carts_user_id_unique"),
    ])
