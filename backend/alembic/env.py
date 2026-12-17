
import sys
from pathlib import Path
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# Projektverzeichnis in den Python-Pfad aufnehmen
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

# Projekt-Imports
from config.settings import settings
from database import Base

# Alle Models importieren, damit SQLAlchemy sie registriert
from models.user_model import User
from models.bot_model import BotModel
from models.price_alarm_model import PriceAlarm
from models.refresh_token_model import RefreshToken
from models.notification_job_model import NotificationJob
from models.notification_preference_model import NotificationPreference

# Alembic-Konfiguration
config = context.config

config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace("%", "%%")
)

# Logging konfigurieren
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadaten für Autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in offline mode."""

    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in online mode."""

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
