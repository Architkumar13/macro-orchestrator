import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.llm.openai_provider import OpenAIProvider


@pytest.mark.asyncio
async def test_extract_parses_json_schema_response() -> None:
    msg = MagicMock(content=json.dumps({"ingredients": [
        {"name": "egg", "qty_text": "2 pcs", "confidence": 0.99}
    ]}))
    choice = MagicMock(message=msg)
    fake_response = MagicMock(choices=[choice])
    fake_completions = MagicMock()
    fake_completions.create = AsyncMock(return_value=fake_response)
    fake_chat = MagicMock(completions=fake_completions)
    fake_client = MagicMock(chat=fake_chat)

    provider = OpenAIProvider(api_key="test", client=fake_client)
    result = await provider.extract_ingredients(b"fake")
    assert result[0].name == "egg"
    assert result[0].qty_text == "2 pcs"


@pytest.mark.asyncio
async def test_chat_json_parses_response() -> None:
    expected = {"calories": 450, "protein_g": 35.5}
    msg = MagicMock(content=json.dumps(expected))
    choice = MagicMock(message=msg)
    fake_response = MagicMock(choices=[choice])
    fake_completions = MagicMock()
    fake_completions.create = AsyncMock(return_value=fake_response)
    fake_chat = MagicMock(completions=fake_completions)
    fake_client = MagicMock(chat=fake_chat)

    provider = OpenAIProvider(api_key="test", client=fake_client)
    schema: dict[str, object] = {
        "type": "object",
        "properties": {
            "calories": {"type": "number"},
            "protein_g": {"type": "number"},
        },
        "required": ["calories", "protein_g"],
        "additionalProperties": False,
    }
    result = await provider.chat_json(
        system="You are a nutrition assistant.",
        user="How many calories in 500g chicken breast?",
        schema=schema,
    )
    assert result == expected


@pytest.mark.asyncio
async def test_extract_raises_on_malformed_input() -> None:
    # Response missing the "ingredients" key entirely
    msg = MagicMock(content=json.dumps({"wrong_key": []}))
    choice = MagicMock(message=msg)
    fake_response = MagicMock(choices=[choice])
    fake_completions = MagicMock()
    fake_completions.create = AsyncMock(return_value=fake_response)
    fake_chat = MagicMock(completions=fake_completions)
    fake_client = MagicMock(chat=fake_chat)

    provider = OpenAIProvider(api_key="test", client=fake_client)
    with pytest.raises(ValueError, match="OpenAIProvider: unexpected response shape"):
        await provider.extract_ingredients(b"fake")


@pytest.mark.asyncio
async def test_chat_json_raises_on_malformed_response() -> None:
    msg = MagicMock(content="not json at all")
    choice = MagicMock(message=msg)
    fake_response = MagicMock(choices=[choice])
    fake_completions = MagicMock()
    fake_completions.create = AsyncMock(return_value=fake_response)
    fake_chat = MagicMock(completions=fake_completions)
    fake_client = MagicMock(chat=fake_chat)

    provider = OpenAIProvider(api_key="test", client=fake_client)
    with pytest.raises(ValueError, match="OpenAIProvider"):
        await provider.chat_json(system="s", user="u", schema={"type": "object"})


@pytest.mark.asyncio
async def test_extract_raises_on_none_content() -> None:
    msg = MagicMock(content=None)
    choice = MagicMock(message=msg, finish_reason="content_filter")
    fake_response = MagicMock(choices=[choice])
    fake_completions = MagicMock()
    fake_completions.create = AsyncMock(return_value=fake_response)
    fake_chat = MagicMock(completions=fake_completions)
    fake_client = MagicMock(chat=fake_chat)

    provider = OpenAIProvider(api_key="test", client=fake_client)
    with pytest.raises(ValueError, match="OpenAIProvider: model returned no text content"):
        await provider.extract_ingredients(b"fake")
