from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, model_validator, ConfigDict, Field


class AlarmType(str, Enum):
    ABSOLUTE_PRICE = "ABSOLUTE_PRICE"
    DYNAMIC_PERCENTAGE = "DYNAMIC_PERCENTAGE"
    TRAILING_STOP = "TRAILING_STOP"
    PRICE_CHANGE_24H = "PRICE_CHANGE_24H"
    ATH_ATL = "ATH_ATL"


class AlarmDirection(str, Enum):
    ABOVE = "ABOVE"  # Preis überschreitet Ziel
    BELOW = "BELOW"  # Preis unterschreitet Ziel
    BOTH = "BOTH"  # Bei relativen Alerts (+/- 5%)


class CreateAlertSchema(BaseModel):
    coin_symbol: str = Field(min_length=1, max_length=20)

    alarm_type: AlarmType
    direction: AlarmDirection

    target_price: Optional[float] = Field(default=None, gt=0)
    target_percentage: Optional[float] = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_alert(self):

        # ABSOLUTE PRICE
        if self.alarm_type == AlarmType.ABSOLUTE_PRICE:

            if self.target_price is None:
                raise ValueError(
                    "ABSOLUTE_PRICE benötigt target_price."
                )

            if self.target_percentage is not None:
                raise ValueError(
                    "ABSOLUTE_PRICE benötigt keinen Prozentwert."
                )

            if self.direction == AlarmDirection.BOTH:
                raise ValueError(
                    "ABSOLUTE_PRICE unterstützt nur ABOVE oder BELOW."
                )

        # DYNAMIC PERCENTAGE
        elif self.alarm_type == AlarmType.DYNAMIC_PERCENTAGE:

            if self.target_percentage is None:
                raise ValueError(
                    "DYNAMIC_PERCENTAGE benötigt target_percentage."
                )

            if self.target_price is not None:
                raise ValueError(
                    "DYNAMIC_PERCENTAGE benötigt keinen target_price."
                )

        # TRAILING STOP
        elif self.alarm_type == AlarmType.TRAILING_STOP:

            if self.target_percentage is None:
                raise ValueError(
                    "TRAILING_STOP benötigt target_percentage."
                )

            if self.target_price is not None:
                raise ValueError(
                    "TRAILING_STOP benötigt keinen target_price."
                )

            if self.direction == AlarmDirection.BOTH:
                raise ValueError(
                    "TRAILING_STOP unterstützt nur ABOVE oder BELOW."
                )

        # 24H PRICE CHANGE
        elif self.alarm_type == AlarmType.PRICE_CHANGE_24H:

            if self.target_percentage is None:
                raise ValueError(
                    "PRICE_CHANGE_24H benötigt target_percentage."
                )

            if self.target_price is not None:
                raise ValueError(
                    "PRICE_CHANGE_24H benötigt keinen target_price."
                )

        # ALL TIME HIGH / ALL TIME LOW
        elif self.alarm_type == AlarmType.ATH_ATL:

            if self.target_price is not None or self.target_percentage is not None:
                raise ValueError(
                    "ATH_ATL benötigt keinen Zielpreis oder Prozentwert."
                )

            if self.direction == AlarmDirection.BOTH:
                raise ValueError(
                    "ATH_ATL unterstützt nur ABOVE oder BELOW."
                )

        return self


class AlertResponseSchema(BaseModel):
    id: int
    user_id: int
    coin_symbol: str

    alarm_type: AlarmType
    direction: AlarmDirection

    reference_price: Optional[float] = None
    target_price: Optional[float] = None
    target_percentage: Optional[float] = None
    timeframe_minutes: Optional[int] = None

    is_active: bool
    is_triggered: bool

    created_at: datetime
    updated_at: datetime
    last_triggered_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
