from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.deps import (
    carts_repo,
    mcp_client,
    proposed_repo,
    runs_repo,
    sku_resolver,
)
from app.core.security import require_user
from app.core.sse import sse_bus
from app.db.repos.carts_repo import CartsRepo
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.db.repos.runs_repo import RunsRepo
from app.domain.types import FoodCart, FoodCartLine, GroceryCart, GroceryCartLine
from app.mcp.client import MCPCommerceClient
from app.services.sku_resolver import SkuResolver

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


# ---------------------------------------------------------------------------
# Grocery cart routes
# ---------------------------------------------------------------------------


class AddGroceryLineRequest(BaseModel):
    ingredient_text: str
    qty_value: float
    qty_unit: str
    source_recipe_id: str | None = None


class RemoveGroceryLineRequest(BaseModel):
    sku_id: str
    qty: int | None = None


class AddAllMissingRequest(BaseModel):
    run_id: str
    recipe_kind: str


def _grocery_badge(cart: GroceryCart) -> dict[str, object]:
    return {
        "type": "cart_updated",
        "cart_kind": "grocery",
        "count": sum(line.qty for line in cart.lines),
        "total_inr": cart.total_inr,
    }


@router.post("/grocery/add", response_model=GroceryCart)
async def add_grocery_line(
    body: AddGroceryLineRequest,
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
    resolver: SkuResolver = Depends(sku_resolver),
    mcp: MCPCommerceClient = Depends(mcp_client),
) -> GroceryCart:
    resolution = await resolver.resolve(
        ingredient_text=body.ingredient_text,
        desired_qty_value=body.qty_value,
        qty_unit=body.qty_unit,
    )
    if resolution is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "no SKU matches this ingredient"
        )
    products = await mcp.search_instamart(body.ingredient_text)
    sku = next((p for p in products if p.id == resolution.sku_id), None)
    if sku is None:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "resolver returned an unknown sku_id",
        )

    cart = await carts.get_grocery(user_id)
    line = next((ln for ln in cart.lines if ln.sku_id == sku.id), None)
    if line is None:
        cart.lines.append(
            GroceryCartLine(
                sku_id=sku.id,
                name=sku.name,
                qty=resolution.qty,
                price_inr=sku.price_inr,
                source_recipe_id=body.source_recipe_id,
            )
        )
    else:
        line.qty += resolution.qty
    cart.total_inr = sum(ln.qty * ln.price_inr for ln in cart.lines)

    await carts.save_grocery(cart)
    await sse_bus.publish_user(user_id, _grocery_badge(cart))
    return cart


@router.post("/grocery/remove", response_model=GroceryCart)
async def remove_grocery_line(
    body: RemoveGroceryLineRequest,
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
) -> GroceryCart:
    cart = await carts.get_grocery(user_id)
    line = next((ln for ln in cart.lines if ln.sku_id == body.sku_id), None)
    if line is None:
        return cart
    if body.qty is None or line.qty <= body.qty:
        cart.lines = [ln for ln in cart.lines if ln.sku_id != body.sku_id]
    else:
        line.qty -= body.qty
    cart.total_inr = sum(ln.qty * ln.price_inr for ln in cart.lines)

    await carts.save_grocery(cart)
    await sse_bus.publish_user(user_id, _grocery_badge(cart))
    return cart


@router.get("/grocery", response_model=GroceryCart)
async def get_grocery(
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
) -> GroceryCart:
    return await carts.get_grocery(user_id)


@router.post("/grocery/add-all-missing", response_model=GroceryCart)
async def add_all_missing(
    body: AddAllMissingRequest,
    user_id: str = Depends(require_user),
    runs: RunsRepo = Depends(runs_repo),
    carts: CartsRepo = Depends(carts_repo),
    resolver: SkuResolver = Depends(sku_resolver),
    mcp: MCPCommerceClient = Depends(mcp_client),
) -> GroceryCart:
    doc = await runs.get(body.run_id)
    if doc is None or doc.get("user_id") != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not found")
    results = doc.get("results") or {}
    recipe = next(
        (r for r in results.get("recipes", []) if r.get("kind") == body.recipe_kind),
        None,
    )
    if recipe is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "recipe kind not in this run"
        )

    cart = await carts.get_grocery(user_id)
    for ing in recipe.get("ingredients", []):
        if ing.get("in_pantry"):
            continue
        resolution = await resolver.resolve(
            ingredient_text=ing["name"],
            desired_qty_value=ing["qty_value"],
            qty_unit=ing["qty_unit"],
        )
        if resolution is None:
            continue
        products = await mcp.search_instamart(ing["name"])
        sku = next((p for p in products if p.id == resolution.sku_id), None)
        if sku is None:
            continue
        line = next((ln for ln in cart.lines if ln.sku_id == sku.id), None)
        if line is None:
            cart.lines.append(
                GroceryCartLine(
                    sku_id=sku.id,
                    name=sku.name,
                    qty=resolution.qty,
                    price_inr=sku.price_inr,
                    source_recipe_id=body.run_id,
                )
            )
        else:
            line.qty += resolution.qty
    cart.total_inr = sum(ln.qty * ln.price_inr for ln in cart.lines)

    await carts.save_grocery(cart)
    await sse_bus.publish_user(user_id, _grocery_badge(cart))
    return cart


# ── Checkout (HITL trigger; non-FSM two-step) ──────────────────────────────


class CheckoutResponse(BaseModel):
    proposed_order_id: str


@router.post("/food/checkout", response_model=CheckoutResponse)
async def checkout_food(
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
) -> CheckoutResponse:
    cart = await carts.get_food(user_id)
    if not cart.lines:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart is empty")
    items = [
        {
            "item_id": ln.item_id,
            "name": ln.name,
            "qty": ln.qty,
            "price_inr": ln.price_inr,
            "restaurant_id": cart.restaurant_id,
        }
        for ln in cart.lines
    ]
    pid = await proposed.create(
        user_id=user_id,
        run_id="cart",
        type_="food",
        items=items,
        total_inr=cart.total_inr,
        nutrition_summary=None,
    )
    await carts.clear_food(user_id)
    await sse_bus.publish_user(
        user_id,
        {"type": "awaiting_hitl", "proposed_order_id": pid, "kind": "food"},
    )
    return CheckoutResponse(proposed_order_id=pid)


@router.post("/grocery/checkout", response_model=CheckoutResponse)
async def checkout_grocery(
    user_id: str = Depends(require_user),
    carts: CartsRepo = Depends(carts_repo),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
) -> CheckoutResponse:
    cart = await carts.get_grocery(user_id)
    if not cart.lines:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart is empty")
    items = [
        {
            "sku_id": ln.sku_id,
            "name": ln.name,
            "qty": ln.qty,
            "price_inr": ln.price_inr,
        }
        for ln in cart.lines
    ]
    pid = await proposed.create(
        user_id=user_id,
        run_id="cart",
        type_="instamart",
        items=items,
        total_inr=cart.total_inr,
        nutrition_summary=None,
    )
    await carts.clear_grocery(user_id)
    await sse_bus.publish_user(
        user_id,
        {"type": "awaiting_hitl", "proposed_order_id": pid, "kind": "grocery"},
    )
    return CheckoutResponse(proposed_order_id=pid)
