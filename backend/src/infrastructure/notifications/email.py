from __future__ import annotations

import logging
from email.message import EmailMessage

import aiosmtplib

logger = logging.getLogger(__name__)


class EmailNotificationSender:
    def __init__(
        self,
        hostname: str,
        port: int,
        username: str,
        password: str,
        from_address: str,
        *,
        use_tls: bool = True,
    ) -> None:
        self._hostname = hostname
        self._port = port
        self._username = username
        self._password = password
        self._from_address = from_address
        self._use_tls = use_tls

    async def send(self, recipient: str, text: str) -> None:
        message = EmailMessage()
        message["From"] = self._from_address
        message["To"] = recipient
        message["Subject"] = "A/B Platform Notification"
        message.set_content(text)
        try:
            await aiosmtplib.send(
                message,
                hostname=self._hostname,
                port=self._port,
                username=self._username,
                password=self._password,
                use_tls=self._use_tls,
            )
        except Exception:
            logger.exception("Failed to send email notification to %s", recipient)
