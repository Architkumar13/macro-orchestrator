import base64
from typing import Any, cast

from anthropic import AsyncAnthropic
from anthropic.types import ToolChoiceToolParam, ToolParam, ToolUseBlock
from pydantic import ValidationError

from app.domain.types import IngredientItem

EXTRACT_TOOL: ToolParam = {
    "name": "emit_ingredients",
    "description": "Emit the list of distinct raw ingredients you see in the image.",
    "input_schema": {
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
    },
}

_EXTRACT_TOOL_CHOICE: ToolChoiceToolParam = {
    "type": "tool",
    "name": "emit_ingredients",
}

IDENTIFY_TOOL: ToolParam = {
    "name": "emit_dish_and_ingredients",
    "description": "Identify the dish in the photo and emit its raw ingredients.",
    "input_schema": {
        "type": "object",
        "properties": {
            "dish_name": {
                "type": "string",
                "description": "Common name of the dish, e.g. 'Butter Chicken'.",
            },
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
    },
}

_IDENTIFY_TOOL_CHOICE: ToolChoiceToolParam = {
    "type": "tool",
    "name": "emit_dish_and_ingredients",
}


def _sniff_image_media_type(image_bytes: bytes) -> str:
    """Detect image format from magic bytes. Anthropic rejects with 400 if the
    declared media_type doesn't match the bytes — don't trust client content_type."""
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if image_bytes.startswith(b"GIF87a") or image_bytes.startswith(b"GIF89a"):
        return "image/gif"
    if image_bytes[:4] == b"RIFF" and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("Unsupported image format — must be JPEG/PNG/GIF/WebP")


class AnthropicProvider:
    name = "anthropic"

    def __init__(
        self,
        api_key: str,
        client: Any | None = None,
        model: str = "claude-haiku-4-5",
    ) -> None:
        self._client: Any = client or AsyncAnthropic(api_key=api_key)
        self._model = model

    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]:
        media_type = _sniff_image_media_type(image_bytes)
        b64 = base64.b64encode(image_bytes).decode()
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            tools=[EXTRACT_TOOL],
            tool_choice=_EXTRACT_TOOL_CHOICE,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": (
                                "List every distinct raw ingredient you can see in this dish. "
                                "Estimate quantities in everyday units. "
                                "Use the emit_ingredients tool."
                            ),
                        },
                    ],
                }
            ],
        )
        for block in response.content:
            is_tool_use = (
                isinstance(block, ToolUseBlock)
                or getattr(block, "type", None) == "tool_use"
            )
            if is_tool_use and getattr(block, "name", None) == "emit_ingredients":
                raw_input = cast(dict[str, Any], block.input)
                try:
                    return [IngredientItem(**i) for i in raw_input["ingredients"]]
                except (KeyError, TypeError, ValidationError) as exc:
                    raise ValueError(
                        f"AnthropicProvider: unexpected tool input shape: {raw_input!r}"
                    ) from exc
        return []

    async def identify_dish_and_ingredients(
        self, image_bytes: bytes
    ) -> tuple[str, list[IngredientItem]]:
        media_type = _sniff_image_media_type(image_bytes)
        b64 = base64.b64encode(image_bytes).decode()
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            tools=[IDENTIFY_TOOL],
            tool_choice=_IDENTIFY_TOOL_CHOICE,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": (
                            "Identify the dish shown in this image and list every distinct "
                            "raw ingredient. Use the emit_dish_and_ingredients tool. "
                            "Use the dish's common name (e.g. 'Butter Chicken')."
                        ),
                    },
                ],
            }],
        )
        for block in response.content:
            is_tool_use = (
                isinstance(block, ToolUseBlock)
                or getattr(block, "type", None) == "tool_use"
            )
            if is_tool_use and getattr(block, "name", None) == "emit_dish_and_ingredients":
                raw_input = cast(dict[str, Any], block.input)
                try:
                    ingredients = [IngredientItem(**i) for i in raw_input["ingredients"]]
                    return raw_input["dish_name"], ingredients
                except (KeyError, TypeError, ValidationError) as exc:
                    raise ValueError(
                        f"AnthropicProvider: unexpected tool input: {raw_input!r}"
                    ) from exc
        raise ValueError(
            "AnthropicProvider: no emit_dish_and_ingredients tool_use block in response"
        )

    async def chat_json(
        self, *, system: str, user: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        emit_tool: ToolParam = {
            "name": "emit",
            "description": "Emit the structured response.",
            "input_schema": schema,
        }
        emit_tool_choice: ToolChoiceToolParam = {"type": "tool", "name": "emit"}
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=system,
            tools=[emit_tool],
            tool_choice=emit_tool_choice,
            messages=[{"role": "user", "content": user}],
        )
        for block in response.content:
            is_tool_use = (
                isinstance(block, ToolUseBlock)
                or getattr(block, "type", None) == "tool_use"
            )
            if is_tool_use and getattr(block, "name", None) == "emit":
                return cast(dict[str, Any], block.input)
        raise ValueError("Anthropic returned no tool_use block")
