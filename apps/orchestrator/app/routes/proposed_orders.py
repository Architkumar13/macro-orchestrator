from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import mcp_client, proposed_repo
from app.core.security import require_user
from app.core.sse import sse_bus
from app.db.repos.proposed_orders_repo import ProposedOrdersRepo
from app.domain.types import ProposedCartItem
from app.mcp.client import MCPCommerceClient

router = APIRouter(prefix="/api/v1/proposed-orders", tags=["proposed-orders"])


@router.get("/{proposed_id}")
async def get_proposed(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
) -> dict[str, Any]:
    doc = await proposed.get(proposed_id)
    if doc is None or doc["user_id"] != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    return {**doc, "_id": str(doc["_id"])}


@router.post("/{proposed_id}/approve")
async def approve_proposed(
    proposed_id: str,
    user_id: str = Depends(require_user),
    proposed: ProposedOrdersRepo = Depends(proposed_repo),
    mcp: MCPCommerceClient = Depends(mcp_client),
) -> dict[str, Any]:
    """Approve a cart-checkout proposal and place the order via MCP.

    For graph-driven (daily-sync) HITL the OrderExecutor node runs through
    the LangGraph interrupt resume; this route is the *non-graph* entry for
    cart-driven checkouts (food + grocery) where there is no FSM to resume.
    Idempotent: re-approving an already-placed order returns the same id.
    """
    doc = await proposed.get(proposed_id)
    if doc is None or doc["user_id"] != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "proposed order not found")
    if doc.get("status") == "placed":
        return {"status": "placed", "order_id": doc.get("order_id")}

    type_ = doc.get("type")
    items = doc.get("items", [])
    if type_ == "food":
        restaurant_id = items[0]["restaurant_id"] if items else None
        if not restaurant_id:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "food proposal missing restaurant_id"
            )
        result = await mcp.place_food_order(
            restaurant_id=restaurant_id,
            items=[{"item_id": it["item_id"], "qty": it["qty"]} for it in items],
        )
    elif type_ == "instamart":
        result = await mcp.place_im_order(
            [
                ProposedCartItem(
                    sku_id=it["sku_id"],
                    name=it["name"],
                    qty=it["qty"],
                    price_inr=it["price_inr"],
                )
                for it in items
            ]
        )
    else:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"unknown proposed-order type: {type_!r}"
        )

    order_id = result.order_id
    await proposed.mark_placed(proposed_id, order_id=order_id)
    await sse_bus.publish_user(
        user_id,
        {"type": "order_placed", "order_id": order_id, "kind": type_},
    )
    return {"status": "placed", "order_id": order_id}
