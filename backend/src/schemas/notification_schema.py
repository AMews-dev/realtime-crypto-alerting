
from pydantic import BaseModel, EmailStr, ConfigDict


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: bool = False
    email_address: EmailStr | None = None

    telegram_enabled: bool = False
    telegram_chat_id: str | None = None

    sms_enabled: bool = False
    phone_number: str | None = None


class NotificationPreferenceResponse(BaseModel):
    id: int
    user_id: int

    email_enabled: bool
    email_address: str | None
    email_verified: bool

    telegram_enabled: bool
    telegram_chat_id: str | None
    telegram_verified: bool

    sms_enabled: bool
    phone_number: str | None
    phone_verified: bool

    model_config = ConfigDict(from_attributes=True)
