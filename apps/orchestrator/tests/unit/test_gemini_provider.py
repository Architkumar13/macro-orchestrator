import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.llm.gemini_provider import GeminiProvider


@pytest.mark.asyncio
async def test_extract_ingredients_parses_json_response() -> None:
    fake_response = MagicMock()
    fake_response.text = json.dumps({
        "ingredients": [
            {"name": "tomato", "qty_text": "2 medium", "confidence": 0.9},
        ]
    })
    fake_model = MagicMock()
    fake_model.generate_content_async = AsyncMock(return_value=fake_response)

    provider = GeminiProvider(api_key="test", model_obj=fake_model)
    result = await provider.extract_ingredients(b"fake")
    assert result[0].name == "tomato"
    assert result[0].qty_text == "2 medium"


@pytest.mark.asyncio
async def test_chat_json_parses_response() -> None:
    expected = {"calories": 450, "protein_g": 35.5}
    fake_response = MagicMock()
    fake_response.text = json.dumps(expected)
    fake_model = MagicMock()
    fake_model.generate_content_async = AsyncMock(return_value=fake_response)

    provider = GeminiProvider(api_key="test", model_obj=fake_model)
    schema: dict[str, object] = {
        "type": "object",
        "properties": {
            "calories": {"type": "number"},
            "protein_g": {"type": "number"},
        },
        "required": ["calories", "protein_g"],
    }
    result = await provider.chat_json(
        system="You are a nutrition assistant.",
        user="How many calories in 500g chicken breast?",
        schema=schema,
    )
    assert result == expected


@pytest.mark.asyncio
async def test_extract_ingredients_raises_on_malformed_input() -> None:
    # Response missing the "ingredients" key entirely
    fake_response = MagicMock()
    fake_response.text = json.dumps({"wrong_key": []})
    fake_model = MagicMock()
    fake_model.generate_content_async = AsyncMock(return_value=fake_response)

    provider = GeminiProvider(api_key="test", model_obj=fake_model)
    with pytest.raises(ValueError, match="GeminiProvider: unexpected response shape"):
        await provider.extract_ingredients(b"fake")


@pytest.mark.asyncio
async def test_chat_json_raises_on_malformed_response() -> None:
    fake_response = MagicMock()
    fake_response.text = "not json at all"
    fake_model = MagicMock()
    fake_model.generate_content_async = AsyncMock(return_value=fake_response)

    provider = GeminiProvider(api_key="test", model_obj=fake_model)
    with pytest.raises(ValueError, match="GeminiProvider"):
        await provider.chat_json(system="s", user="u", schema={"type": "object"})
