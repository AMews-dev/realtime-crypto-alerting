import asyncio

from sqlalchemy.orm import Session

from repositories.bot_repository import BotRepository, BotInfoResponse
from services.notification_service import NotificationService

from utils.symbols import normalize_pair
from workers.bot_worker import Bot
import logging
from models.bot_model import BotModel
from database import SessionLocal
from exceptions.bot_exceptions import BotNotFoundError, BotRunningError

ws_url = "wss://stream.binance.com:9443/ws"
completeUrl = "wss://stream.binance.com:9443/ws/btcusdt@trade"


class BotManager:
    def __init__(self, notification_queue: asyncio.Queue, notification_service: NotificationService):

        self.notification_queue = notification_queue
        self.notification_service = notification_service
        self.active_bots: dict[str, Bot] = {}

    async def start_bot(self, bot_id: int) -> BotInfoResponse:
        with SessionLocal() as db:
            repo = BotRepository(db)
            bot_info = repo.get_by_id(bot_id)

            if bot_info is None:
                raise BotNotFoundError(str(bot_id))
            symbol = bot_info.symbol.upper()
            # test if bot already exist in ram
            existing_bot = self.active_bots.get(symbol)
            if (
                    existing_bot is not None
                    and existing_bot.task is not None
                    and not existing_bot.task.done()
            ):
                raise BotRunningError(symbol)

            # set db status running
            was_updated = repo.set_running(bot_id, True)
            if not was_updated:
                raise BotNotFoundError(str(bot_id))
            db.commit()

            # Aktuelles Bot-Objekt nach dem Commit erneut laden
            refreshed_bot = repo.get_by_id(bot_id)
            if refreshed_bot is None:
                raise BotNotFoundError(str(bot_id))

        # create bot object and start asyncio task
        new_bot = Bot(
            db_bot=refreshed_bot,
            notification_queue=self.notification_queue,
            notification_service=self.notification_service
        )
        self.active_bots[symbol] = new_bot
        new_bot.task = asyncio.create_task(new_bot.run())

        return refreshed_bot

    async def stop_bot(self, bot_id: int) -> BotInfoResponse:

        with SessionLocal() as db:
            repo = BotRepository(db)

            bot_info = repo.get_by_id(bot_id)

            if bot_info is None:
                raise BotNotFoundError(str(bot_id))

            symbol = bot_info.symbol.upper()
            active_bot = self.active_bots.pop(symbol, None)

        # Laufenden Bot-Task stoppen
        if active_bot is not None:
            if active_bot.task is not None and not active_bot.task.done():
                active_bot.task.cancel()

                try:
                    await active_bot.task
                except asyncio.CancelledError:
                    pass

        # Datenbankstatus aktualisieren
        with SessionLocal() as db:
            repo = BotRepository(db)

            success = repo.set_running(bot_id, False)

            if not success:
                raise BotNotFoundError(str(bot_id))

            db.commit()

            # Aktualisiertes Bot-Objekt laden
            updated_bot = repo.get_by_id(bot_id)

            if updated_bot is None:
                raise BotNotFoundError(str(bot_id))

            return updated_bot

    async def stop_all_bots(self):
        for bot in list(self.active_bots.values()):
            await self.stop_bot(bot.id)

    def update_bot(self):
        pass

    async def delete_bot(self, symbol: str, db: Session):
        db_bot = db.query(BotModel).filter(
            BotModel.symbol == symbol
        ).first()

        if db_bot is None:
            raise BotNotFoundError(symbol)

        bot_id = db_bot.id

        # Laufenden Bot zuerst stoppen
        await self.stop_bot(bot_id)

        # Bot aus Datenbank löschen
        db.delete(db_bot)
        db.commit()

        logging.info(
            "Bot %s erfolgreich aus Datenbank und RAM gelöscht.",
            symbol,
        )

    async def restore_active_bots(self) -> None:
        logging.info("Starte Wiederherstellung der aktiven Bots aus der Datenbank...")
        print("Lade aktive Bots aus der DB...")

        with SessionLocal() as db:
            repo = BotRepository(db)
            running_bots = repo.get_active()  # z. B. gibt Liste von BotInfoResponse oder IDs zurück

        if not running_bots:
            logging.info("Keine aktiven Bots zum Wiederherstellen gefunden.")
            return

        logging.info("Gefunden: %s Bots werden nacheinander gestartet.", len(running_bots))

        for bot_item in running_bots:
            try:
                await self.start_bot(bot_item.id)
                await asyncio.sleep(1)
            except Exception:
                    logging.exception(
                    "Fehler beim Wiederherstellen von Bot %s",
                    bot_item.id
                )

    async def reload_bot_alerts(self, symbol: str) -> None:
        normalized_symbol = normalize_pair(symbol)

        bot = self.active_bots.get(normalized_symbol)

        if bot is None:
            logging.info("Kein aktiver Bot im RAM für %s gefunden.", normalized_symbol)
            return

        await bot.load_alerts()

        logging.info("RAM-Cache für Bot '%s' erfolgreich aktualisiert.", normalized_symbol)


if __name__ == "__main__":
    # Testcode nur beim direkten Aufruf
    data1 = {
        "id": 1,
        "symbol": "XRP",
        "threshold": 1.5
    }
