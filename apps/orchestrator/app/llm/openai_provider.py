import base64
import json
from typing import Any

from openai import AsyncOpenAI
from pydantic import ValidationError

from app.domain.types import IngredientItem

# OpenAI strict mode requires additionalProperties: False on every object level.
# This schema is OpenAI-specific — Gemini's schema must NOT carry that keyword.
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
                "additionalProperties": False,
            },
        }
    },
    "required": ["ingredients"],
    "additionalProperties": False,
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
                "additionalProperties": False,
            },
        },
    },
    "required": ["dish_name", "ingredients"],
    "additionalProperties": False,
}


class OpenAIProvider:
    name = "openai"

    def __init__(
        self,
        api_key: str,
        client: Any | None = None,
        model: str = "gpt-4o",
    ) -> None:
        self._client: Any = client or AsyncOpenAI(api_key=api_key)
        self._model: str = model

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        b64 = base64.b64encode(image_bytes).decode()
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text":
                        "List every distinct raw ingredient with quantities. "
                        "Output JSON only."},
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "ingredients",
                    "strict": True,
                    "schema": INGREDIENTS_SCHEMA,
                },
            },
        )
        content = response.choices[0].message.content
        if content is None:
            raise ValueError(
                "OpenAIProvider: model returned no text content "
                f"(finish_reason={response.choices[0].finish_reason!r})"
            )
        try:
            data: dict[str, Any] = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"OpenAIProvider: model returned non-JSON: {content!r}"
            ) from exc
        try:
            return [IngredientItem(**i) for i in data["ingredients"]]
        except (KeyError, TypeError, ValidationError) as exc:
            raise ValueError(
                f"OpenAIProvider: unexpected response shape: {data!r}"
            ) from exc

    async def identify_dish_and_ingredients(
        self, image_bytes: bytes
    ) -> tuple[str, list[IngredientItem]]:
        b64 = base64.b64encode(image_bytes).decode()
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text":
                        "Identify the dish (common name) and list every raw ingredient "
                        "with quantities. Output JSON only."},
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "dish_and_ingredients",
                    "strict": True,
                    "schema": IDENTIFY_SCHEMA,
                },
            },
        )
        content = response.choices[0].message.content
        if content is None:
            raise ValueError(
                "OpenAIProvider: model returned no text content "
                f"(finish_reason={response.choices[0].finish_reason!r})"
            )
        try:
            data: dict[str, Any] = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"OpenAIProvider: model returned non-JSON: {content!r}"
            ) from exc
        try:
            ingredients = [IngredientItem(**i) for i in data["ingredients"]]
            return data["dish_name"], ingredients
        except (KeyError, TypeError, ValidationError) as exc:
            raise ValueError(
                f"OpenAIProvider: unexpected response shape: {data!r}"
            ) from exc

    async def chat_json(
        self, *, system: str, user: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "out", "strict": True, "schema": schema},
            },
        )
        content = response.choices[0].message.content
        if content is None:
            raise ValueError(
                "OpenAIProvider: model returned no text content "
                f"(finish_reason={response.choices[0].finish_reason!r})"
            )
        try:
            result: dict[str, Any] = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"OpenAIProvider: model returned non-JSON: {content!r}"
            ) from exc
        return result
