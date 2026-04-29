from typing import Any, Protocol

from app.domain.types import IngredientItem


class LLMProvider(Protocol):
    name: str

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        """Vision -> structured list of raw ingredients with qty + confidence."""
        ...

    async def chat_json(
        self, *, system: str, user: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        """Text reasoning that returns JSON conforming to schema."""
        ...
