import os
# Test-Konfiguration setzen, bevor database.py importiert wird
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key"
import sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.pool.impl import StaticPool


# Sicherstellen, dass `src` im Importpfad liegt, egal von wo `pytest` gestartet wird


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from database import Base, get_db  # noqa: E402
import models.bot_model  # noqa: F401, E402 – registriert BotModel auf Base.metadata
import models.user_model
import models.coin_model
import models.price_alarm_model
import api.routes.auth as auth_module


class FakeUser:
    def __init__(self, user_id: int, email: str, hashedPassword: str, isAdmin: bool = False):
        self.id = user_id
        self.email = email
        self.hashedPassword = hashedPassword
        self.isAdmin = isAdmin


@pytest.fixture
def fake_user():
    return FakeUser(
        user_id=1,
        email="trader@example.com",
        hashedPassword="hashed:pw123",
        isAdmin=False,
    )


@pytest.fixture
def auth_client(make_router_client):
    client, app = make_router_client(
        (auth_module.router, "/api/auth"),
        overrides={
            get_db: lambda: None
        },
        limiter=getattr(auth_module, "limiter", None),
    )

    yield client

    client.close()
    app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def make_router_client(monkeypatch):
    """Baut eine schlanke Test-App für einen oder mehrere Router ohne schweren Lifespan."""
    created_apps: list[FastAPI] = []

    def _build(
            *routers_with_prefix,
            overrides=None,
            state=None,
            limiter=None,
    ):
        app = FastAPI()

        if limiter is not None:
            monkeypatch.setattr(
                limiter,
                "enabled",
                False,
                raising=False,
            )

        for item in routers_with_prefix:
            if isinstance(item, tuple):
                router, prefix = item
                app.include_router(router, prefix=prefix)
            else:
                app.include_router(item)

        if overrides:
            app.dependency_overrides.update(overrides)

        if state:
            for key, value in state.items():
                setattr(app.state, key, value)

        return TestClient(app), app

    yield _build
