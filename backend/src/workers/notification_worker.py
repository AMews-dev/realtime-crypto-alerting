
import asyncio
import logging

from services.notification_service import NotificationService
from services.notification_exceptions import NotificationDeliveryError

logger = logging.getLogger(__name__)


class NotificationWorker:
    def __init__(
        self,
        notification_service: NotificationService,
        poll_interval: float = 2.0,
    ):
        self._notification_service = notification_service
        self._poll_interval = poll_interval
        self._running = False

    async def run(self):
        """Verarbeitet ausstehende Benachrichtigungen dauerhaft."""

        self._running = True
        logger.info("NotificationWorker gestartet.")

        try:
            while self._running:
                try:
                    job = await self._notification_service.get_next_job()

                    if job is None:
                        await asyncio.sleep(self._poll_interval)
                        continue

                    await self._process_job(job)

                except asyncio.CancelledError:
                    logger.info("NotificationWorker wird beendet.")
                    raise

                except Exception:
                    # Unerwarteter Fehler außerhalb der eigentlichen Zustellung.
                    # Worker läuft weiter, damit ein einzelner Fehler ihn
                    # nicht dauerhaft beendet.
                    logger.exception(
                        "Unerwarteter Fehler im NotificationWorker."
                    )
                    await asyncio.sleep(self._poll_interval)

        finally:
            self._running = False
            logger.info("NotificationWorker beendet.")

    async def _process_job(self, job: dict):
        """Verarbeitet einen einzelnen Benachrichtigungsauftrag."""

        job_id = job["id"]

        try:
            await self._notification_service.send_notification(job)

            await self._notification_service.mark_sent(job_id)

            logger.info(
                "Benachrichtigung erfolgreich versendet. Job-ID: %s",
                job_id,
            )

        except asyncio.CancelledError:
            # Abbruch niemals als normalen Versandfehler behandeln.
            raise

        except NotificationDeliveryError as exc:
            # Erwarteter Fehler beim Versand, z. B. SMTP oder Telegram.
            logger.warning(
                "Versand fehlgeschlagen. Job-ID: %s, Fehler: %s",
                job_id,
                exc,
            )

            await self._notification_service.mark_failed(
                job_id,
                str(exc),
            )

        except Exception:
            # Unerwarteter Fehler, z. B. Programmier- oder Datenfehler.
            logger.exception(
                "Unerwarteter Fehler bei Benachrichtigungsjob %s.",
                job_id,
            )

            await self._notification_service.mark_failed(
                job_id,
                "Unerwarteter interner Fehler beim Versand.",
            )

    def stop(self):
        """Fordert den Worker zum Beenden auf."""
        self._running = False
