from pathlib import Path
from typing import Any

import resend
from jinja2 import Template

# apps/orchestrator/app/integrations/resend_client.py -> parents[2] = orchestrator/
_TEMPLATE_PATH = Path(__file__).resolve().parents[2] / "templates" / "daily_nudge.html"


class ResendClient:
    def __init__(self, *, api_key: str, from_email: str) -> None:
        resend.api_key = api_key
        self._from = from_email
        self._template = Template(_TEMPLATE_PATH.read_text())

    async def send_daily_nudge(
        self,
        *,
        to: str,
        remaining_protein: float,
        remaining_calories: float,
        recommended: dict[str, Any] | None,
        approval_url: str,
    ) -> str:
        html = self._template.render(
            remaining_protein=int(remaining_protein),
            remaining_calories=int(remaining_calories),
            recommended=recommended,
            approval_url=approval_url,
        )
        result = resend.Emails.send(
            {
                "from": self._from,
                "to": [to],
                "subject": "Your macro nudge for tonight",
                "html": html,
            }
        )
        return result["id"]
