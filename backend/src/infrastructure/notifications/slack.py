from __future__ import annotations

import logging

from slack_sdk.web.async_client import AsyncWebClient

logger = logging.getLogger(__name__)


class SlackNotificationSender:
    def __init__(self, bot_token: str) -> None:
        self._client = AsyncWebClient(token=bot_token)

    async def send(self, recipient: str, text: str) -> None:
        try:
            await self._client.chat_postMessage(channel=recipient, text=text)
        except Exception:
            logger.exception("Failed to send Slack notification to %s", recipient)
