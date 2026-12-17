from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update, or_, case
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal
from models.notification_preference_model import NotificationPreference
from models.notification_job_model import NotificationJob
from models.price_alarm_model import PriceAlarm


class NotificationRepository:

    def get_preferences(self, user_id: int):
        with SessionLocal() as db:
            preference = db.query(NotificationPreference).filter(
                NotificationPreference.user_id == user_id
            ).first()

            if preference is None:
                return None

            # Daten kopieren, bevor die Session geschlossen wird.
            return {
                "email_enabled": preference.email_enabled,
                "email_address": preference.email_address,
                "email_verified": preference.email_verified,
                "telegram_enabled": preference.telegram_enabled,
                "telegram_chat_id": preference.telegram_chat_id,
                "telegram_verified": preference.telegram_verified,
                "sms_enabled": preference.sms_enabled,
                "phone_number": preference.phone_number,
                "phone_verified": preference.phone_verified,
            }

    def save_preferences(self, user_id: int, data: dict):
        with SessionLocal() as db:
            preference = db.query(NotificationPreference).filter(
                NotificationPreference.user_id == user_id
            ).first()

            if preference is None:
                preference = NotificationPreference(user_id=user_id)
                db.add(preference)

            allowed_fields = {
                "email_enabled",
                "email_address",
                "telegram_enabled",
                "telegram_chat_id",
                "sms_enabled",
                "phone_number",
            }

            for key, value in data.items():
                if key in allowed_fields:
                    setattr(preference, key, value)

            db.commit()
            db.refresh(preference)

            return preference

    def create_jobs(self, jobs: list[dict]):
        with SessionLocal() as db:
            db.add_all([
                NotificationJob(**job)
                for job in jobs
            ])
            db.commit()

    def claim_next_job(self):
        with SessionLocal() as db:
            now = datetime.now(timezone.utc)
            stale_time = now - timedelta(minutes=5)

            # Hängengebliebene Jobs wieder freigeben.
            db.execute(
                update(NotificationJob)
                .where(
                    NotificationJob.status == "PROCESSING",
                    or_(
                        NotificationJob.locked_at < stale_time, #  sicherstellen das locket_at nicht in der zukunft liegt
                        NotificationJob.locked_at.is_(None),
                    ),
                )
                .values(
                    status=case(
                        (NotificationJob.attempts >= 5, "FAILED"),
                        else_="PENDING",
                    ),
                    locked_at=None,
                )
            )

            # Job exklusiv beanspruchen.
            statement = (
                select(NotificationJob)
                .where(NotificationJob.status == "PENDING")
                .order_by(NotificationJob.created_at)
                .limit(1)
                .with_for_update(skip_locked=True)
            )

            job = db.execute(statement).scalar_one_or_none()

            if job is None:
                db.commit()
                return None

            job.status = "PROCESSING"
            job.locked_at = now
            job.attempts += 1

            result = {
                "id": job.id,
                "channel": job.channel,
                "recipient": job.recipient,
                "subject": job.subject,
                "message": job.message,
                "attempts": job.attempts,
            }

            db.commit()
            return result

    def mark_sent(self, job_id: int):
        with SessionLocal() as db:
            job = db.get(NotificationJob, job_id)

            if job:
                job.status = "SENT"
                job.sent_at = datetime.now(timezone.utc)
                job.locked_at = None
                job.last_error = None
                db.commit()

    def mark_failed(
            self,
            job_id: int,
            error: str,
            max_attempts: int = 5,
    ):
        with SessionLocal() as db:
            job = db.get(NotificationJob, job_id)

            if job:
                job.last_error = error[:4000]
                job.locked_at = None

                job.status = (
                    "FAILED"
                    if job.attempts >= max_attempts
                    else "PENDING"
                )

                db.commit()


def trigger_alarms_and_create_jobs(
        self,
        triggered: list[dict],
        symbol: str,
        triggered_price: float,
) -> list[int]:
    if not triggered:
        return []

    triggered_ids = [alarm["id"] for alarm in triggered]

    with SessionLocal() as db:
        try:
            # 1. Nur Alarme aktualisieren, die noch nicht ausgelöst wurden.
            result = db.execute(
                update(PriceAlarm)
                .where(
                    PriceAlarm.id.in_(triggered_ids),
                    PriceAlarm.is_active.is_(True),
                    PriceAlarm.is_triggered.is_(False),
                )
                .values(
                    is_triggered=True,
                    is_active=False,
                    last_triggered_at=datetime.now(timezone.utc),
                )
                .returning(PriceAlarm.id)
            )

            updated_ids = list(result.scalars().all())
            updated_set = set(updated_ids)

            # 2. Nur für tatsächlich aktualisierte Alarme Jobs erstellen.
            jobs = []

            for alarm in triggered:
                if alarm["id"] not in updated_set:
                    continue

                preference = db.query(NotificationPreference).filter(
                    NotificationPreference.user_id == alarm["user_id"]
                ).first()

                if preference is None:
                    continue

                message = (
                    f"Dein {symbol}-Alarm wurde ausgelöst!\n\n"
                    f"Aktueller Kurs: {triggered_price}\n"
                    f"Alarm-ID: {alarm['id']}"
                )

                if (
                        preference.email_enabled
                        and preference.email_verified
                        and preference.email_address
                ):
                    jobs.append(
                        NotificationJob(
                            user_id=alarm["user_id"],
                            alarm_id=alarm["id"],
                            channel="EMAIL",
                            recipient=preference.email_address,
                            subject=f"{symbol} - Preisalarm ausgelöst",
                            message=message,
                            status="PENDING",
                        )
                    )

                if (
                        preference.telegram_enabled
                        and preference.telegram_verified
                        and preference.telegram_chat_id
                ):
                    jobs.append(
                        NotificationJob(
                            user_id=alarm["user_id"],
                            alarm_id=alarm["id"],
                            channel="TELEGRAM",
                            recipient=preference.telegram_chat_id,
                            subject=None,
                            message=message,
                            status="PENDING",
                        )
                    )

            # 3. Jobs und Alarmänderungen gemeinsam speichern.
            if jobs:
                db.add_all(jobs)

            db.commit()

            return updated_ids

        except Exception:
            db.rollback()
            raise
