
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.ws.connection_manager import ConnectionManager
from security import decode_jwt

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


def get_connection_manager(websocket: WebSocket) -> ConnectionManager:
    return websocket.app.state.connection_manager


def authenticate_websocket(websocket: WebSocket) -> dict:
    cookie_token = websocket.cookies.get("access_token")

    if not cookie_token:
        raise ValueError("Access token missing")

    token = cookie_token.removeprefix("Bearer ").strip()

    payload = decode_jwt(token)

    if not payload.get("sub"):
        raise ValueError("Invalid token payload")

    return payload


@router.websocket("/ws/prices")
async def websocket_prices(websocket: WebSocket) -> None:

    try:
        payload = authenticate_websocket(websocket)

    except Exception:
        logger.warning("WebSocket-Verbindung wegen ungültigem Token abgelehnt.")

        await websocket.close(code=1008)
        return

    manager = get_connection_manager(websocket)

    await manager.connect(websocket)

    logger.info(
        "WebSocket authentifiziert für User %s",
        payload["sub"],
    )

    try:
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        logger.info("Client hat WebSocket sauber geschlossen.")

    except Exception:
        logger.exception("Fehler auf WebSocket-Verbindung")

    finally:
        manager.disconnect(websocket)
