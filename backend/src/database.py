from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

from config.settings import settings

if settings.DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
    )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """Prüft, ob PostgreSQL erreichbar ist."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        print("✅ [DATABASE] PostgreSQL-Verbindung erfolgreich.")
        return True

    except Exception:
        print("❌ [DATABASE] PostgreSQL nicht erreichbar.")
        return False
