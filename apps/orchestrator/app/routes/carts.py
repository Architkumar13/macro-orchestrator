from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.deps import carts_repo, mcp_client
from app.core.security import require_user
from app.core.sse import sse_bus
from app.db.repos.carts_repo import CartsRepo
from app.domain.types import FoodCart, FoodCartLine
from app.mcp.client import MCPCommerceClient

router = APIRouter(prefix="/api/v1/cart", tags=["carts"])

# Swiggy Builders MCP enforces ₹1000 max for v1; we mirror the cap up-front.
FOOD_CART_MAX_INR = 1000


class AddFoodLineRequest(BaseModel):
    run_id: str | None = None
    restaurant_id: str
    item_id: str
    qty: int = 1
    force_clear: bool = False


class RemoveFoodLineRequest(BaseModel):
    item_id: str
    qty: int | None = None  # None = remove the whole line


def _badge(cart: FoodCart) -> dict[str, object]:
    return {
        "type": "cart_updated",
        "cart_kind": "food",
        "count": sum(line.qty for line in cart.lines),
        "total_inr": cart.total_inr,
    }


@router.post("/food/add", response_model=FoodCart)
async def add_food_line(
    body: AddFoodLineRequest,
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
    mcp: MCPCommerceClient = Depends(mcp_client),
) -> FoodCart:
    cart = await carts.get_food(user_id)

    # Single-restaurant invariant: if a non-empty cart pins a restaurant, a new
    # restaurant requires `force_clear=True` (the UI confirms first).
    if cart.lines and cart.restaurant_id != body.restaurant_id:
        if not body.force_clear:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail={
                    "code": "different_restaurant",
                    "current_restaurant_id": cart.restaurant_id,
                },
            )
        cart = FoodCart(
            user_id=user_id, restaurant_id=None, lines=[], total_inr=0
        )

    menu = await mcp.list_menu(body.restaurant_id)
    item = next((m for m in menu if m.id == body.item_id), None)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "menu item not found")

    new_total = cart.total_inr + item.price_inr * body.qty
    if new_total > FOOD_CART_MAX_INR:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={"code": "cart_total_exceeded", "max_inr": FOOD_CART_MAX_INR},
        )

    existing = next((ln for ln in cart.lines if ln.item_id == body.item_id), None)
    if existing is None:
        cart.lines.append(
            FoodCartLine(
                item_id=body.item_id,
                name=item.name,
                qty=body.qty,
                price_inr=item.price_inr,
            )
        )
    else:
        existing.qty += body.qty
    cart.restaurant_id = body.restaurant_id
    cart.total_inr = new_total

    await carts.save_food(cart)
    await sse_bus.publish_user(user_id, _badge(cart))
    return cart


@router.post("/food/remove", response_model=FoodCart)
async def remove_food_line(
    body: RemoveFoodLineRequest,
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
) -> FoodCart:
    cart = await carts.get_food(user_id)
    line = next((ln for ln in cart.lines if ln.item_id == body.item_id), None)
    if line is None:
        return cart
    if body.qty is None or line.qty <= body.qty:
        cart.lines = [ln for ln in cart.lines if ln.item_id != body.item_id]
    else:
        line.qty -= body.qty
    cart.total_inr = sum(ln.qty * ln.price_inr for ln in cart.lines)
    if not cart.lines:
        cart.restaurant_id = None

    await carts.save_food(cart)
    await sse_bus.publish_user(user_id, _badge(cart))
    return cart


@router.get("/food", response_model=FoodCart)
async def get_food(
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
) -> FoodCart:
    return await carts.get_food(user_id)
