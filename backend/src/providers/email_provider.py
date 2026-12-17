
import os
import logging
from email.message import EmailMessage

import aiosmtplib

from services.notification_exceptions import NotificationDeliveryError

logger = logging.getLogger(__name__)


class EmailProvider:
    @staticmethod

    async def send_email(
        self,
        recipient: str,
        subject: str,
        message: str,
    ) -> None:

        try:
            email = EmailMessage()

            email["From"] = os.environ["SMTP_FROM"]
            email["To"] = recipient
            email["Subject"] = subject

            email.set_content(message)

            await aiosmtplib.send(
                email,
                hostname=os.environ["SMTP_HOST"],
                port=int(os.environ.get("SMTP_PORT", "587")),
                username=os.environ["SMTP_USERNAME"],
                password=os.environ["SMTP_PASSWORD"],
                start_tls=True,
            )

            logger.info(
                "E-Mail erfolgreich versendet an %s",
                recipient,
            )

        except (aiosmtplib.SMTPException, OSError) as exc:
            logger.warning(
                "SMTP-Versand fehlgeschlagen an %s: %s",
                recipient,
                exc,
            )

            raise NotificationDeliveryError(
                f"E-Mail konnte nicht versendet werden: {exc}"
            ) from exc
