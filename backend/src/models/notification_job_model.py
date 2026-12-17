from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
)

from database import Base


class NotificationJob(Base):
    __tablename__ = "notification_jobs"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    alarm_id = Column(
        Integer,
        ForeignKey("price_alarm.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    channel = Column(String(20), nullable=False)
    recipient = Column(String(255), nullable=False)

    subject = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)

    status = Column(
        String(20),
        default="PENDING",
        nullable=False,
        index=True,
    )

    attempts = Column(Integer, default=0, nullable=False)
    last_error = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    sent_at = Column(DateTime(timezone=True), nullable=True)
    locked_at = Column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        Index(
            "ix_notification_jobs_status_created",
            "status",
            "created_at",
        ),
        UniqueConstraint(
            "alarm_id",
            "channel",
            name="uq_notification_alarm_channel"
        ),
    )
