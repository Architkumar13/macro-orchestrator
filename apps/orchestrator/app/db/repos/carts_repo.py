from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import FoodCart, GroceryCart


class CartsRepo:
    """One Mongo doc per user per cart kind. food_carts and grocery_carts are
    independent collections; checkout / clear is the only cross-cart action."""

    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
        self._food = db["food_carts"]
        self._grocery = db["grocery_carts"]

    async def get_food(self, user_id: str) -> FoodCart:
        doc = await self._food.find_one({"user_id": user_id})
        if doc is None:
            return FoodCart(user_id=user_id, restaurant_id=None, lines=[], total_inr=0)
        return FoodCart(**{k: v for k, v in doc.items() if k != "_id"})

    async def save_food(self, cart: FoodCart) -> None:
        await self._food.replace_one(
            {"user_id": cart.user_id}, cart.model_dump(), upsert=True
        )

    async def clear_food(self, user_id: str) -> None:
        await self.save_food(FoodCart(user_id=user_id, restaurant_id=None, lines=[], total_inr=0))

    async def get_grocery(self, user_id: str) -> GroceryCart:
        doc = await self._grocery.find_one({"user_id": user_id})
        if doc is None:
            return GroceryCart(user_id=user_id, lines=[], total_inr=0)
        return GroceryCart(**{k: v for k, v in doc.items() if k != "_id"})

    async def save_grocery(self, cart: GroceryCart) -> None:
        await self._grocery.replace_one(
            {"user_id": cart.user_id}, cart.model_dump(), upsert=True
        )

    async def clear_grocery(self, user_id: str) -> None:
        await self.save_grocery(GroceryCart(user_id=user_id, lines=[], total_inr=0))
