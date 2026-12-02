from datetime import timedelta

from models.user_model import User
from repositories.user_repository import UserRepository
from serverpackage.utils.security import create_access_token, hash_password, verify_pw, create_refresh_token, decode_jwt


class EmailAlreadyExistsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InvalidTokenError(Exception):
    pass


class AuthService:
    def __init__(
        self,
        user_repo: UserRepository,
        hash_pw_fn=hash_password,
        verify_pw_fn=verify_pw,
        create_access_token_fn=create_access_token,
        create_refresh_token_fn=create_refresh_token,
        decode_jwt_fn=decode_jwt,
    ):
        self.user_repo = user_repo
        self.hash_pw = hash_pw_fn
        self.verify_pw = verify_pw_fn
        self.create_access_token = create_access_token_fn
        self.create_refresh_token = create_refresh_token_fn
        self.decode_jwt = decode_jwt_fn

    def register_user(self, email: str, password: str):
        if self.user_repo.get_by_email(str(email)):
            raise EmailAlreadyExistsError("email already exists")

        hashed = self.hash_pw(password)

        new_user = self.user_repo.create(email, hashed)
        token_data = {"sub": str(new_user.id), "is_admin": getattr(new_user, "isAdmin", False)}
        access_token = self.create_access_token(token_data)
        return new_user, access_token

    def login_user(self, email: str, password: str):
        user = self.user_repo.get_by_email(str(email))
        stored_hash = getattr(user, "hashedPassword", getattr(user, "hashedPassword", None)) if user else None
        if not user or not stored_hash or not self.verify_pw(password, stored_hash):
            raise InvalidCredentialsError("Invalid email or password")

        token_data = {
            "sub": str(user.id),
            "is_admin": getattr(user, "is_admin", getattr(user, "isAdmin", False)),
        }
        access_token = self.create_access_token(token_data, expires_delta=timedelta(minutes=15))
        refresh_token = self.create_refresh_token(token_data, expires_delta=timedelta(days=7))
        return user, access_token, refresh_token

    def refresh_access_token(self, refresh_token_str: str):
        if not refresh_token_str:
            raise InvalidTokenError("Missing refresh token")

        try:
            payload = self.decode_jwt(refresh_token_str)
        except Exception as exc:
            raise InvalidTokenError("Invalid or expired refresh token") from exc

        if payload.get("type") != "refresh":
            raise InvalidTokenError("Invalid token type")

        user_id = payload.get("sub")
        if not user_id:
            raise InvalidTokenError("Invalid token payload")

        return self.create_access_token(
            {"sub": str(user_id), "isAdmin": payload.get("isAdmin", False)},
            expires_delta=timedelta(minutes=15),
        )
