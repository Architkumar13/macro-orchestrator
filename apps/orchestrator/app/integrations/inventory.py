from typing import Any

import httpx
from pydantic import BaseModel


class PantryItem(BaseModel):
    id: str
    user_id: str
    name: str
    qty: float
    unit: str
    low_stock_threshold: float


class InventoryClient:
    def __init__(
        self, *, base_url: str, http_client: httpx.AsyncClient | None = None
    ) -> None:
        self._base = base_url.rstrip("/")
        self._http = http_client or httpx.AsyncClient(timeout=10.0)

    async def list_pantry(self, *, user_id: str, clerk_jwt: str) -> list[PantryItem]:
        r = await self._http.get(
            f"{self._base}/api/v1/pantry",
            headers={"Authorization": f"Bearer {clerk_jwt}"},
        )
        r.raise_for_status()
        body: dict[str, Any] = r.json()
        return [PantryItem(**i) for i in body.get("items", [])]
