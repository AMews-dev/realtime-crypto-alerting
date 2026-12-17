import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.ws.connection_manager import ConnectionManager
from security import decode_jwt

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


def get_connection_manager(websocket: WebSocket) -> ConnectionManager:
    return websocket.app.state.connection_manager


def authenticate_websocket(websocket: WebSocket) -> int:
    cookie_token = websocket.cookies.get("access_token")

    if not cookie_token:
        raise ValueError("Access token missing")

    token = cookie_token.removeprefix("Bearer ").strip()

    payload = decode_jwt(token)

    if not payload or not payload.get("sub"):
        raise ValueError("Invalid token payload")

    user_id = int(payload["sub"])

    return user_id


@router.websocket("/ws/prices")
async def websocket_prices(websocket: WebSocket) -> None:
    try:
        user_id = authenticate_websocket(websocket)

    except (ValueError, TypeError, KeyError):

        logger.warning("Ungültiges WebSocket-Token.")

        await websocket.close(code=1008)

        return

    manager = get_connection_manager(websocket)

    await manager.connect(
        websocket=websocket,
        user_id=user_id,
    )

    logger.info(
        "WebSocket authentifiziert für User %s",
        user_id,
    )

    try:
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        logger.info(
            "WebSocket-Verbindung von User %s geschlossen.",
            user_id,
        )

    except asyncio.CancelledError:
        raise

    except (RuntimeError, OSError):
        logger.exception(
            "Fehler auf WebSocket-Verbindung von User %s",
            user_id,
        )

    finally:
        manager.disconnect(
            websocket=websocket,
            user_id=user_id,
        )
