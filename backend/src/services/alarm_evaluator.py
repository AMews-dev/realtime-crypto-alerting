from datetime import datetime, timezone
from math import isfinite

from sqlalchemy.orm import Session

from models.price_alarm_model import (
    PriceAlarm,
    AlarmType,
    AlarmDirection,
)


def evaluate_alarm_condition(
    alarm: PriceAlarm,
    current_price: float,
    change24h_pct: float | None = None,
) -> bool:
    """
    Prüft einen einzelnen Alarm.

    change24h_pct:
        Prozentuale 24h-Veränderung aus dem Exchange-Ticker.

    Bei TRAILING_STOP wird reference_price aktualisiert:
        BELOW = bisheriger Höchstkurs
        ABOVE = bisheriger Tiefstkurs
    """

    if not isfinite(current_price) or current_price <= 0:
        return False

    # 1. Absoluter Zielpreis
    if alarm.alarm_type == AlarmType.ABSOLUTE_PRICE:

        if alarm.target_price is None or alarm.target_price <= 0:
            return False

        if alarm.direction == AlarmDirection.ABOVE:
            return current_price >= alarm.target_price

        if alarm.direction == AlarmDirection.BELOW:
            return current_price <= alarm.target_price

        return False

    # 2. Prozentuale Veränderung seit Erstellung
    if alarm.alarm_type == AlarmType.DYNAMIC_PERCENTAGE:

        if (
            alarm.reference_price is None
            or alarm.reference_price <= 0
            or alarm.target_percentage is None
            or alarm.target_percentage <= 0
        ):
            return False

        change_pct = (
            (current_price - alarm.reference_price)
            / alarm.reference_price
        ) * 100

        if alarm.direction == AlarmDirection.ABOVE:
            return change_pct >= alarm.target_percentage

        if alarm.direction == AlarmDirection.BELOW:
            return change_pct <= -alarm.target_percentage

        if alarm.direction == AlarmDirection.BOTH:
            return abs(change_pct) >= alarm.target_percentage

        return False

    # 3. Trailing Stop
    if alarm.alarm_type == AlarmType.TRAILING_STOP:

        if (
            alarm.reference_price is None
            or alarm.reference_price <= 0
            or alarm.target_percentage is None
            or alarm.target_percentage <= 0
        ):
            return False

        # Stop-Loss: Höchstkurs nachziehen.
        if alarm.direction == AlarmDirection.BELOW:

            if current_price > alarm.reference_price:
                alarm.reference_price = current_price

            trigger_price = alarm.reference_price * (
                1 - alarm.target_percentage / 100
            )

            return current_price <= trigger_price

        # Trailing Take-Profit: Tiefstkurs nachziehen.
        if alarm.direction == AlarmDirection.ABOVE:

            if current_price < alarm.reference_price:
                alarm.reference_price = current_price

            trigger_price = alarm.reference_price * (
                1 + alarm.target_percentage / 100
            )

            return current_price >= trigger_price

        return False

    # 4. Prozentuale Veränderung innerhalb der letzten 24 Stunden
    if alarm.alarm_type == AlarmType.PRICE_CHANGE_24H:

        if (
            change24h_pct is None
            or not isfinite(change24h_pct)
            or alarm.target_percentage is None
            or alarm.target_percentage <= 0
        ):
            return False

        if alarm.direction == AlarmDirection.ABOVE:
            return change24h_pct >= alarm.target_percentage

        if alarm.direction == AlarmDirection.BELOW:
            return change24h_pct <= -alarm.target_percentage

        if alarm.direction == AlarmDirection.BOTH:
            return abs(change24h_pct) >= alarm.target_percentage

        return False

    # ATH_ATL und nicht unterstützte Typen lösen hier nicht aus.
    return False


def process_price_tick(
    db: Session,
    coin_symbol: str,
    current_price: float,
    change24h_pct: float | None = None,
) -> list[PriceAlarm]:
    """
    Wird bei jedem neuen Exchange-Preis-Tick aufgerufen.

    Gibt die ausgelösten Alarme zurück.
    """

    if not isfinite(current_price) or current_price <= 0:
        return []

    symbol = coin_symbol.upper()

    try:
        active_alarms = (
            db.query(PriceAlarm)
            .filter(
                PriceAlarm.coin_symbol == symbol,
                PriceAlarm.is_active.is_(True),
                PriceAlarm.is_triggered.is_(False),
            )
            .all()
        )

        if not active_alarms:
            return []

        triggered_alarms = []
        has_changes = False

        for alarm in active_alarms:
            old_reference_price = alarm.reference_price

            triggered = evaluate_alarm_condition(
                alarm=alarm,
                current_price=current_price,
                change24h_pct=change24h_pct,
            )

            # Trailing-Stop-Referenzkurs wurde aktualisiert.
            if alarm.reference_price != old_reference_price:
                has_changes = True

            if triggered:
                alarm.is_triggered = True
                alarm.is_active = False
                alarm.last_triggered_at = datetime.now(timezone.utc)

                triggered_alarms.append(alarm)
                has_changes = True

        if has_changes:
            db.commit()

        for alarm in triggered_alarms:
            print(
                f"ALARM AUSGELÖST | "
                f"ID: {alarm.id} | "
                f"User: {alarm.user_id} | "
                f"{alarm.coin_symbol} | "
                f"Preis: {current_price}"
            )

        return triggered_alarms

    except Exception:
        db.rollback()
        raise
