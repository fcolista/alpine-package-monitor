"""Notification backends (Telegram via aiohttp, console)."""

from __future__ import annotations

import logging

import aiohttp

logger = logging.getLogger(__name__)


class Notifier:
    """Send notifications to console and/or Telegram."""

    def __init__(
        self,
        bot_token: str | None = None,
        chat_id: str | None = None,
        enabled: bool = True,
    ) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.enabled = enabled

    def console(self, message: str) -> None:
        """Print a message to stdout."""
        print(message)

    async def telegram(self, message: str) -> None:
        """Send a message via Telegram bot asynchronously."""
        if not self.enabled or not self.bot_token or not self.chat_id:
            return

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "HTML",
        }

        try:
            async with (
                aiohttp.ClientSession() as session,
                session.post(url, data=payload) as response,
            ):
                if response.status == 200:
                    logger.info("Telegram notification sent successfully")
                else:
                    text = await response.text()
                    logger.error("Telegram failed: %s %s", response.status, text)
        except Exception as exc:  # noqa: BLE001 - network errors are expected
            logger.error("Error sending Telegram notification: %s", exc)

    async def notify(self, message: str) -> None:
        """Send a message to all enabled channels."""
        self.console(message)
        await self.telegram(message)
