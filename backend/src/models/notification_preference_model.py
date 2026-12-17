
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
)

from database import Base


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    email_enabled = Column(Boolean, default=False, nullable=False)
    email_address = Column(String(255), nullable=True)
    email_verified = Column(Boolean, default=False, nullable=False)

    telegram_enabled = Column(Boolean, default=False, nullable=False)
    telegram_chat_id = Column(String(100), nullable=True)
    telegram_verified = Column(Boolean, default=False, nullable=False)

    sms_enabled = Column(Boolean, default=False, nullable=False)
    phone_number = Column(String(30), nullable=True)
    phone_verified = Column(Boolean, default=False, nullable=False)
