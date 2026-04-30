import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.llm.anthropic_provider import AnthropicProvider


@pytest.mark.asyncio
async def test_extract_ingredients_parses_tool_use_response() -> None:
    fixture = json.loads(
        Path("tests/fixtures/llm_responses/anthropic_extract.json").read_text()
    )
    fake_response = MagicMock()
    fake_response.content = []
    for item in fixture["content"]:
        block = MagicMock()
        block.type = item["type"]
        block.name = item.get("name")  # attribute assignment, not constructor
        block.input = item.get("input")
        fake_response.content.append(block)
    fake_messages = MagicMock()
    fake_messages.create = AsyncMock(return_value=fake_response)
    fake_client = MagicMock(messages=fake_messages)

    provider = AnthropicProvider(api_key="test", client=fake_client)
    result = await provider.extract_ingredients(b"\x89PNG\r\n\x1a\nfake")
    assert len(result) == 3
    assert result[0].name == "chicken breast"
    assert result[0].qty_text == "500g"


@pytest.mark.asyncio
async def test_extract_ingredients_returns_empty_on_no_tool_use_block() -> None:
    fake_response = MagicMock()
    fake_response.content = [MagicMock(type="text", name=None, input=None)]
    fake_messages = MagicMock()
    fake_messages.create = AsyncMock(return_value=fake_response)
    fake_client = MagicMock(messages=fake_messages)

    provider = AnthropicProvider(api_key="test", client=fake_client)
    result = await provider.extract_ingredients(b"\x89PNG\r\n\x1a\nfake")
    assert result == []


@pytest.mark.asyncio
async def test_chat_json_parses_tool_use_response() -> None:
    expected_output = {"calories": 450, "protein_g": 35.5}
    fake_block = MagicMock()
    fake_block.type = "tool_use"
    fake_block.name = "emit"
    fake_block.input = expected_output

    fake_response = MagicMock()
    fake_response.content = [fake_block]
    fake_messages = MagicMock()
    fake_messages.create = AsyncMock(return_value=fake_response)
    fake_client = MagicMock(messages=fake_messages)

    provider = AnthropicProvider(api_key="test", client=fake_client)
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
    assert result == expected_output


@pytest.mark.asyncio
async def test_extract_ingredients_ignores_wrong_tool_name() -> None:
    fake_block = MagicMock()
    fake_block.type = "tool_use"
    fake_block.name = "some_other_tool"
    fake_block.input = {"ingredients": [{"name": "x", "qty_text": "1"}]}
    fake_response = MagicMock(content=[fake_block])
    fake_messages = MagicMock()
    fake_messages.create = AsyncMock(return_value=fake_response)
    fake_client = MagicMock(messages=fake_messages)

    provider = AnthropicProvider(api_key="test", client=fake_client)
    assert await provider.extract_ingredients(b"\x89PNG\r\n\x1a\nx") == []
