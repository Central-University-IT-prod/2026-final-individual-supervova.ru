from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

logger = logging.getLogger(__name__)


def _resolve_chat_id(recipient: str) -> int | str:
    """Convert recipient to the correct type expected by Telegram Bot API.

    Telegram accepts:
    - integer user/group/channel ID  → must be int
    - @username string for public channels → str starting with '@'
    Storing IDs as strings is common, so we try int conversion first.
    """
    if recipient.startswith("@"):
        return recipient
    try:
        return int(recipient)
    except ValueError:
        return recipient


class TelegramNotificationSender:
    def __init__(self, bot_token: str) -> None:
        self._bot = Bot(
            token=bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )

    async def send(self, recipient: str, text: str) -> None:
        chat_id = _resolve_chat_id(recipient)
        try:
            await self._bot.send_message(chat_id=chat_id, text=text)
        except Exception:
            logger.exception("Failed to send Telegram notification to %s", recipient)

    async def close(self) -> None:
        await self._bot.session.close()
