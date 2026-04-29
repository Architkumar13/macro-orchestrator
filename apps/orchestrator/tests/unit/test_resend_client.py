from unittest.mock import patch

import pytest

from app.integrations.resend_client import ResendClient


@pytest.mark.asyncio
async def test_send_daily_nudge_renders_template() -> None:
    client = ResendClient(api_key="test", from_email="bot@example.com")
    with patch("resend.Emails.send") as send:
        send.return_value = {"id": "email_123"}
        result = await client.send_daily_nudge(
            to="user@example.com",
            remaining_protein=45,
            remaining_calories=900,
            recommended={
                "name": "Murgh Biryani",
                "protein_g": 38,
                "calories": 580,
                "price_inr": 349,
                "restaurant": "Behrouz",
            },
            approval_url="https://app.example.com/sync/r1",
        )
    assert result == "email_123"
    args, _ = send.call_args
    payload = args[0]
    assert "Murgh Biryani" in payload["html"]
    assert payload["to"] == ["user@example.com"]
    assert payload["from"] == "bot@example.com"


@pytest.mark.asyncio
async def test_send_daily_nudge_handles_no_recommendation() -> None:
    client = ResendClient(api_key="test", from_email="bot@example.com")
    with patch("resend.Emails.send") as send:
        send.return_value = {"id": "email_456"}
        result = await client.send_daily_nudge(
            to="user@example.com",
            remaining_protein=20,
            remaining_calories=500,
            recommended=None,
            approval_url="https://app.example.com/sync/r2",
        )
    assert result == "email_456"
    payload = send.call_args[0][0]
    assert "No nearby meal" in payload["html"]
    assert "Review &amp; approve" not in payload["html"]
