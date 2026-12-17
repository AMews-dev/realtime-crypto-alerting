import asyncio
import logging
import json
import websockets
from sqlalchemy.exc import SQLAlchemyError
from services.alarm_evaluator import evaluate_alarm_condition
from database import SessionLocal
from models.price_alarm_model import PriceAlarm


class Bot:
    def __init__(
            self,
            db_bot,
            notification_queue,
            notification_service,
    ) -> None:

        self.id = db_bot.id
        self.symbol = db_bot.symbol.upper()
        self.notification_queue = notification_queue
        self.notification_service = notification_service

        self.running = False

        self.stream_url = f"wss://stream.binance.com:9443/ws/{self.symbol}@ticker"

        self.cached_alerts = []
        self.task: asyncio.Task | None = None

    async def load_alerts(self) -> None:
        """Lädt alle aktiven, noch nicht ausgelösten Alarme für das Symbol in den RAM."""
        base, _, quote = self.symbol.partition("/")
        quote_asset = quote or "USDT"
        compact_pair = f"{base}"

        with SessionLocal() as db:
            alarms = (
                db.query(PriceAlarm)
                .filter(
                    PriceAlarm.coin_symbol.in_([
                        base,
                        compact_pair,
                        self.symbol,
                    ]),
                    PriceAlarm.is_active.is_(True),
                    PriceAlarm.is_triggered.is_(False),
                )
                .all()
            )

            self.cached_alerts = [
                {
                    "id": a.id,
                    "user_id": a.user_id,
                    "coin_symbol": a.coin_symbol,
                    "alarm_type": a.alarm_type,
                    "direction": a.direction,
                    "target_price": a.target_price,
                    "target_percentage": a.target_percentage,
                    "reference_price": a.reference_price,
                }
                for a in alarms
            ]

        logging.info(
            "[%s] %s Alarme geladen",
            self.id,
            len(self.cached_alerts),
        )

    def __repr__(self):
        return f"Bot(id={self.id}, symbol='{self.symbol}', running={self.running}, stream={self.stream_url})"

    async def run(self):
        self.running = True

        print(f"[{self.id}] Bot läuft...")
        print(self.running)

        logging.info(f"[{self.id}] Starting Bot")
        await self.load_alerts()
        try:
            while self.running:
                try:
                    async with websockets.connect(self.stream_url) as ws:
                        logging.info(f"[{self.id}] Connected to {self.stream_url}")
                        print(f"[{self.id}] Verbunden mit {self.stream_url}")

                        async for msg in ws:
                            if not self.running:
                                break

                            data = json.loads(msg)
                            if 'c' not in data:
                                continue
                            current_price = float(data['c'])  # Aktueller Preis von Binance
                            change_24h = float(data.get("P", 0.0))
                            # change_24h = float(data['P'])
                            pair = data['s']
                            # Preissignal an Frontend weiterleiten
                            if self.notification_queue:
                                await self.notification_queue.put({
                                    "type": "PRICE_UPDATE",
                                    "symbol": self.symbol,
                                    "pair": pair,
                                    "price": current_price,
                                    "change24h": change_24h
                                })

                            triggered = [
                                alarm
                                for alarm in list(self.cached_alerts)
                                if evaluate_alarm_condition(alarm, current_price)
                            ]

                            if triggered:
                                await self._handle_triggered_alerts(triggered, current_price)

                except asyncio.CancelledError:
                    logging.info("[%s] Task für %s gecancelt.", self.id, self.symbol)
                    raise
                except Exception as e:
                    logging.error("[%s] Fehler im WebSocket %s: %s", self.id, self.symbol, e)
                    print(f"Fehler im WebSocket {self.symbol}: {e}")
                    await asyncio.sleep(5)

        finally:
            self.running = False
            logging.info("[%s] Bot für %s gestoppt.", self.id, self.symbol)

    async def _handle_triggered_alerts(
            self,
            triggered: list[dict],
            current_price: float,
    ):
        if not triggered:
            return

        try:
            updated_ids = (
                await self.notification_service.trigger_alarms_and_create_jobs(
                    triggered=triggered,
                    symbol=self.symbol,
                    triggered_price=current_price,
                )
            )

        except SQLAlchemyError:
            logging.exception(
                "[%s] Fehler beim Speichern der Alarme und Benachrichtigungsjobs",
                self.id,
            )
            return

        updated_set = set(updated_ids)

        # Nur erfolgreich gespeicherte Alarme aus dem Cache entfernen.
        self.cached_alerts = [
            alarm
            for alarm in self.cached_alerts
            if alarm["id"] not in updated_set
        ]

        # Erfolgreich ausgelöste Alarme protokollieren.
        for alarm in triggered:
            if alarm["id"] in updated_set:
                logging.info(
                    "ALARM AUSGELÖST [ID: %s] %s bei %s",
                    alarm["id"],
                    self.symbol,
                    current_price,
                )


if __name__ == "__main__":
    # Testcode nur beim direkten Aufruf
    # from ..models.bot_model import Bot, BotCreate
    data1 = {
        "id": 1,
        "symbol": "XRP",
        "threshold": 1.5
    }
