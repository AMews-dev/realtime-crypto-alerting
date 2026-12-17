import asyncio
import logging

from api.ws.connection_manager import ConnectionManager

logger = logging.getLogger(__name__)



class QueueBroadcaster:

    def __init__(
        self,
        queue: asyncio.Queue,
        connection_manager: ConnectionManager
    ):
        self._queue = queue
        self._connection_manager = connection_manager

    async def run(self):
        logger.info("Queue-Listener gestartet...")

        while True:
            event = await self._queue.get()

            try:
                event_type = event.get("type")

                # Kursupdates an alle verbundenen Nutzer
                if event_type == "PRICE_UPDATE":
                    await self._connection_manager.broadcast(event)

                # Alarm nur an den Besitzer senden
                elif event_type == "ALARM_TRIGGERED":
                    user_id = event.get("user_id")

                    if user_id is None:
                        logger.warning(
                            "ALARM_TRIGGERED ohne user_id erhalten"
                        )
                        continue

                    await self._connection_manager.send_to_user(
                        user_id=int(user_id),
                        message=event
                    )

                else:
                    logger.warning(
                        "Unbekannter Event-Typ: %s",
                        event_type
                    )

            except asyncio.CancelledError:
                raise

            except (RuntimeError, OSError, TypeError, ValueError, KeyError):
                logger.exception(

                    "Fehler beim Verarbeiten eines Queue-Events"

                )

            finally:
                self._queue.task_done()