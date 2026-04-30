import json
from typing import Any

import google.generativeai as genai
from pydantic import ValidationError

from app.domain.types import IngredientItem

INGREDIENTS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ingredients": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "qty_text": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["name", "qty_text"],
            },
        }
    },
    "required": ["ingredients"],
}

IDENTIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "dish_name": {"type": "string"},
        "ingredients": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "qty_text": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["name", "qty_text"],
            },
        },
    },
    "required": ["dish_name", "ingredients"],
}


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model_obj: Any | None = None,
        model: str = "gemini-1.5-pro",
    ) -> None:
        self._model: Any
        if model_obj is None:
            # genai.configure() mutates global SDK state. Single-tenant MVP — see Task 5.5 factory.
            genai.configure(api_key=api_key)  # type: ignore[attr-defined]
            self._model = genai.GenerativeModel(model_name=model)  # type: ignore[attr-defined]
        else:
            self._model = model_obj

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        prompt = (
            "List every distinct raw ingredient you can see in this dish, with "
            "approximate quantities in everyday units. Return only JSON."
        )
        response = await self._model.generate_content_async(
            [{"mime_type": "image/jpeg", "data": image_bytes}, prompt],
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": INGREDIENTS_SCHEMA,
            },
        )
        try:
            data: dict[str, Any] = json.loads(response.text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"GeminiProvider: failed to parse JSON from response: {response.text!r}"
            ) from exc
        try:
            return [IngredientItem(**i) for i in data["ingredients"]]
        except (KeyError, TypeError, ValidationError) as exc:
            raise ValueError(
                f"GeminiProvider: unexpected response shape: {data!r}"
            ) from exc

    async def identify_dish_and_ingredients(
        self, image_bytes: bytes
    ) -> tuple[str, list[IngredientItem]]:
        prompt = (
            "Identify the dish in this image (common name) and list every distinct "
            "raw ingredient with approximate quantities. Return only JSON."
        )
        response = await self._model.generate_content_async(
            [{"mime_type": "image/jpeg", "data": image_bytes}, prompt],
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": IDENTIFY_SCHEMA,
            },
        )
        try:
            data: dict[str, Any] = json.loads(response.text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"GeminiProvider: failed to parse JSON from response: {response.text!r}"
            ) from exc
        try:
            ingredients = [IngredientItem(**i) for i in data["ingredients"]]
            return data["dish_name"], ingredients
        except (KeyError, TypeError, ValidationError) as exc:
            raise ValueError(
                f"GeminiProvider: unexpected response shape: {data!r}"
            ) from exc

    async def chat_json(
        self, *, system: str, user: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        response = await self._model.generate_content_async(
            [system + "\n\n" + user],
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": schema,
            },
        )
        try:
            result: dict[str, Any] = json.loads(response.text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"GeminiProvider: failed to parse JSON from chat response: {response.text!r}"
            ) from exc
        return result
