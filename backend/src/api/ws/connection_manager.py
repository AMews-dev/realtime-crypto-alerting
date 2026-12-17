
import asyncio
import logging

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:

    def __init__(self) -> None:
        # Benutzer-ID -> Menge seiner WebSocket-Verbindungen
        self._connections: dict[int, set[WebSocket]] = {}

    async def connect(
        self,
        websocket: WebSocket,
        user_id: int,
    ) -> None:
        await websocket.accept()

        self._connections.setdefault(user_id, set()).add(websocket)

        logger.info(
            "Benutzer %s verbunden. Aktive Benutzer: %d",
            user_id,
            len(self._connections),
        )

    def disconnect(
        self,
        websocket: WebSocket,
        user_id: int,
        ) -> None:
        user_connections = self._connections.get(user_id)

        if user_connections is None:
            return

        user_connections.discard(websocket)

        if not user_connections:
            self._connections.pop(user_id, None)

        logger.info(
            "Benutzer %s getrennt. Aktive Benutzer: %d",
            user_id,
            len(self._connections),
        )

    async def broadcast(self, message: dict) -> None:
        """Sendet öffentliche Kursupdates an alle Nutzer."""

        connections = [
            (user_id, ws)
            for user_id, sockets in self._connections.items()
            for ws in list(sockets)
        ]

        if not connections:
            return



        async def send(user_id: int, ws: WebSocket):
            try:
                await ws.send_json(message)

            except (WebSocketDisconnect, RuntimeError, OSError):
                self.disconnect(ws, user_id)

            except Exception:
                logger.exception(
                    "Fehler beim Senden an Benutzer %s",
                    user_id,
                )
                self.disconnect(ws, user_id)

        await asyncio.gather(
            *(send(user_id, ws) for user_id, ws in connections),
            return_exceptions=True
        )

    async def send_to_user(
        self,
        user_id: int,
        message: dict,
    ) -> None:
        """Sendet eine Nachricht ausschließlich an einen Benutzer."""

        connections = list(self._connections.get(user_id, set()))

        if not connections:
            logger.info(
                "Benutzer %s ist nicht verbunden. Nachricht nicht zugestellt.",
                user_id,
            )
            return

        async def send(ws: WebSocket):
            try:
                await ws.send_json(message)

            except (WebSocketDisconnect, RuntimeError, OSError):
                self.disconnect(ws, user_id)

            except Exception:
                logger.exception(
                    "Fehler beim Senden an Benutzer %s",
                    user_id,
                )
                self.disconnect(ws, user_id)

        await asyncio.gather(
            *(send(ws) for ws in connections),
            return_exceptions=True
        )
