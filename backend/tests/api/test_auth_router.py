from api.routes import auth as auth_module
from database import get_db

from unittest.mock import MagicMock

from services.auth_service import InvalidCredentialsError


#! TEST HTPP_Endpoints with FASTAI TESTCLIENt
class FakeUser:
    def __init__(self, user_id: int, email: str, hashed_password: str, is_admin: bool = False):
        self.id = user_id
        self.email = email
        self.hashedPassword = hashed_password
        self.isAdmin = is_admin


def test_login_success_sets_cookies(auth_client, fake_user, monkeypatch):
    mock_service = MagicMock()

    mock_service.login_user.return_value = (
        fake_user,
        "acc-jwt",
        "ref-jwt",
    )

    monkeypatch.setitem(
        auth_client.app.dependency_overrides,
        auth_module.get_auth_service,
        lambda: mock_service,
    )

    res = auth_client.post(
        "/api/auth/login",
        json={
            "email": fake_user.email,
            "password": "test-password",
        },
    )

    assert res.status_code == 200
    assert res.json()["status"] == "Erfolgreich eingeloggt"
    cookie_val = res.cookies.get("access_token")
    assert cookie_val is not None
    assert cookie_val.strip('"') == "Bearer acc-jwt"

    # Prüfen, ob der Service korrekt aufgerufen wurde:
    mock_service.login_user.assert_called_once_with(
        email=fake_user.email,
        password="test-password",
    )


def test_login_invalid_credentials_returns_401(auth_client, monkeypatch):
    mock_service = MagicMock()

    mock_service.login_user.side_effect = InvalidCredentialsError()

    monkeypatch.setitem(
        auth_client.app.dependency_overrides,
        auth_module.get_auth_service,
        lambda: mock_service,
    )

    res = auth_client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "wrong",
        },
    )

    assert res.status_code == 401
    assert res.json()["detail"] == "Email or Password incorrect."