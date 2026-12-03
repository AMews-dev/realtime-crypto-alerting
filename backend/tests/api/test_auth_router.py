from api.routes import auth as auth_module
from database import get_db


#! TEST HTPP_Endpoints with FASTAI TESTCLIENt
class FakeUser:
    def __init__(self, user_id: int, email: str, hashed_password: str, is_admin: bool = False):
        self.id = user_id
        self.email = email
        self.hashedPassword = hashed_password
        self.isAdmin = is_admin


def test_login_success_sets_cookies(auth_client, fake_user, monkeypatch):
    monkeypatch.setattr(auth_module, "FindUser", lambda email, db: fake_user)
    monkeypatch.setattr(auth_module, "verify_pw", lambda plain, hashed: hashed == f"hashed:{plain}")
    monkeypatch.setattr(auth_module, "create_access_token", lambda data, expires_delta=None: "acc-jwt")
    monkeypatch.setattr(auth_module, "create_refresh_token", lambda data, expires_delta=None: "ref-jwt")

    res = auth_client.post(
        "/api/auth/login",
        json={"email": "trader@example.com", "password": "pw123"},
    )

    assert res.status_code == 200
    assert res.json()["status"] == "Erfolgreich eingeloggt"
    cookie_val = res.cookies.get("access_token")
    assert cookie_val is not None
    assert cookie_val.strip('"') == "Bearer acc-jwt"


def test_login_invalid_credentials_returns_401(auth_client, monkeypatch):
    monkeypatch.setattr(auth_module, "FindUser", lambda email, db: None)

    res = auth_client.post(
        "/api/auth/login",
        json={"email": "unknown@example.com", "password": "wrong"},
    )

    assert res.status_code == 401
