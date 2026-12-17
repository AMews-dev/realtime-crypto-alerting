from dotenv import load_dotenv
from pathlib import Path
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import alerts
from api.routes import auth
from api.routes import bots
from api.ws.websocket_routes import router as ws_router
from manager import BotManager
from config.settings import settings
from models.bot_model import BotModel
from contextlib import asynccontextmanager
from database import check_db_connection, SessionLocal
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from providers.email_provider import EmailProvider
from providers.telegram_provider import TelegramProvider
from repositories.notification_repository import NotificationRepository
from services.notification_service import NotificationService
from utils.limiter import Limiter
import logging

import asyncio
from api.ws.connection_manager import ConnectionManager
from workers.notification_worker import NotificationWorker
from workers.queue_broadcaster import QueueBroadcaster
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
logger = logging.getLogger(__name__)


def seed_initial_bot():
    db = SessionLocal()

    try:
        existing_bot = db.query(BotModel).filter(
            BotModel.symbol == "btc"
        ).first()

        if existing_bot:
            return

        bot = BotModel(symbol="btc")
        db.add(bot)
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Datenbank-Verbindung prüfen
    if not check_db_connection():
        raise RuntimeError(
            "Server-Start abgebrochen: Datenbank nicht erreichbar."
        )

    # Gemeinsame Queue für Live-Kursupdates
    notification_queue: asyncio.Queue = asyncio.Queue()

    # WebSocket-Verbindungen und Kurs-Broadcaster
    connection_manager = ConnectionManager()
    broadcaster = QueueBroadcaster(
        notification_queue,
        connection_manager,
    )

    # Benachrichtigungsdienst einmalig erstellen
    notification_repository = NotificationRepository()

    email_provider = EmailProvider()
    telegram_provider = TelegramProvider()

    notification_service = NotificationService(
        repository=notification_repository,
        telegram_provider=telegram_provider,
        email_provider=email_provider,
    )

    # Genau ein NotificationWorker für das gesamte Backend
    notification_worker = NotificationWorker(notification_service)

    # BotManager bekommt denselben NotificationService
    manager = BotManager(
        notification_queue=notification_queue,
        notification_service=notification_service,
    )

    # Objekte in app.state verfügbar machen
    app.state.notification_worker = notification_worker
    app.state.notification_queue = notification_queue
    app.state.connection_manager = connection_manager
    app.state.bot_manager = manager
    app.state.notification_service = notification_service

    await manager.restore_active_bots()


    #Base.metadata.create_all(bind=engine)
    seed_initial_bot()

    # Hintergrund-Tasks starten
    broadcaster_task = asyncio.create_task(
        broadcaster.run(),
        name="queue-broadcaster",
    )

    notification_worker_task = asyncio.create_task(
        notification_worker.run(),
        name="notification-worker",
    )



    try:
        yield

    finally:
        logger.info("Server wird heruntergefahren...")

        # 1. Alle Binance-Bots stoppen
        await manager.stop_all_bots()

        # 2. NotificationWorker stoppen
        notification_worker.stop()
        notification_worker_task.cancel()

        try:
            await notification_worker_task
        except asyncio.CancelledError:
            pass

        # 3. QueueBroadcaster stoppen
        broadcaster_task.cancel()

        try:
            await broadcaster_task
        except asyncio.CancelledError:
            pass


limiter = Limiter(key_func=get_remote_address)

app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origins = [
    settings.FRONTEND_ORIGIN
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(alerts.router)
app.include_router(auth.router, prefix="/api/auth")
app.include_router(bots.router)
app.include_router(ws_router)

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.APP_ENV == "development"
    )
