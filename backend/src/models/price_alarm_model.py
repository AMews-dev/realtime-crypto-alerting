from sqlalchemy import Enum, Column, Integer, String, Boolean, Float, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship

from schemas.price_alert_schema import AlarmType, AlarmDirection
from models.user_model import Base
from datetime import datetime, timezone


# __table_args__ = (
#         # Erstellt einen kombinierten Index für die exakte Abfrage deines Workers
#         Index("idx_active_coin", "coin_symbol", "is_active"),
#     )

class PriceAlarm(Base):
    __tablename__ = "price_alarm"

    __table_args__ = (
        Index(
            "idx_active_coin",
            "coin_symbol",
            "is_active",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    coin_symbol = Column(
        String(20),
        nullable=False,
        index=True,
    )

    alarm_type = Column(
        Enum(AlarmType, name="alarmtype"),
        nullable=False,
        default=AlarmType.ABSOLUTE_PRICE,
    )

    direction = Column(
        Enum(AlarmDirection, name="alarmdirection"),
        nullable=False,
    )

    target_price = Column(Float, nullable=True)
    target_percentage = Column(Float, nullable=True)

    # Bei DYNAMIC_PERCENTAGE:
    # Ausgangspreis bei Erstellung.
    #
    # Bei TRAILING_STOP:
    # Aktueller Höchst- oder Tiefstkurs.
    reference_price = Column(Float, nullable=True)

    # Für spätere timeframe-basierte Alarme reserviert.
    timeframe_minutes = Column(Integer, nullable=True)

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
    )

    is_triggered = Column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    last_triggered_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    user = relationship(
        "User",
        back_populates="alarms",
    )

