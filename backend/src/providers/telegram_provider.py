
import os
import logging

import httpx

from services.notification_exceptions import NotificationDeliveryError

logger = logging.getLogger(__name__)


class TelegramProvider:

    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

        if not self.bot_token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN fehlt")

        self.api_url = (
            f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        )

    async def send_message(
        self,
        chat_id: str,
        message: str,
    ) -> dict:

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    self.api_url,
                    json={
                        "chat_id": chat_id,
                        "text": message,
                    },
                )

                response.raise_for_status()

                result = response.json()

                if not result.get("ok"):
                    raise NotificationDeliveryError(
                        "Telegram konnte die Nachricht nicht versenden."
                    )

                logger.info(
                    "Telegram-Nachricht erfolgreich versendet."
                )

                return result

        except NotificationDeliveryError:
            raise

        except httpx.HTTPError as exc:
            logger.warning(
                "Telegram-Versand fehlgeschlagen: %s",
                exc,
            )

            raise NotificationDeliveryError(
                f"Telegram-Versand fehlgeschlagen: {exc}"
            ) from exc
