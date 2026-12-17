import asyncio
import logging

from repositories.notification_repository import NotificationRepository
from providers.email_provider import EmailProvider
from providers.telegram_provider import TelegramProvider

logger = logging.getLogger(__name__)


class NotificationService:

    def __init__(
            self,
            repository: NotificationRepository,
            telegram_provider: TelegramProvider,
            email_provider: EmailProvider,
    ):
        self.repository = repository
        self.telegram_provider = telegram_provider
        self.email_provider = email_provider

    async def get_next_job(self):
        return await asyncio.to_thread(
            self.repository.claim_next_job
        )

    async def send_notification(self, job: dict):
        channel = job["channel"]

        if channel == "TELEGRAM":
            await self.telegram_provider.send_message(
                chat_id=job["recipient"],
                message=job["message"],
            )

        elif channel == "EMAIL":
            await self.email_provider.send_email(
                recipient=job["recipient"],
                subject=job["subject"] or "Crypto Price Alert",
                message=job["message"],
            )

        else:
            raise ValueError(
                f"Unbekannter Benachrichtigungskanal: {channel}"
            )

    async def mark_sent(self, job_id: int):
        await asyncio.to_thread(
            self.repository.mark_sent,
            job_id,
        )

    async def mark_failed(self, job_id: int, error: str):
        await asyncio.to_thread(
            self.repository.mark_failed,
            job_id,
            error,
        )

    async def trigger_alarms_and_create_jobs(
            self,
            triggered: list[dict],
            symbol: str,
            triggered_price: float,
    ) -> list[int]:
        return await asyncio.to_thread(
            self.repository.trigger_alarms_and_create_jobs,
            triggered,
            symbol,
            triggered_price,
        )
