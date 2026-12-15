from datetime import timedelta, datetime, timezone
from uuid import uuid4

from repositories.refresh_token_repository import RefreshTokenRepository
from repositories.user_repository import UserRepository
from security import create_access_token, hash_password, verify_pw, create_refresh_token, decode_jwt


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
        refresh_repo: RefreshTokenRepository,
        hash_pw_fn=hash_password,
        verify_pw_fn=verify_pw,
        create_access_token_fn=create_access_token,
        create_refresh_token_fn=create_refresh_token,
        decode_jwt_fn=decode_jwt,
    ):
        self.user_repo = user_repo
        self.refresh_repo = refresh_repo

        self.hash_pw = hash_pw_fn
        self.verify_pw = verify_pw_fn
        self.create_access_token = create_access_token_fn
        self.create_refresh_token = create_refresh_token_fn
        self.decode_jwt = decode_jwt_fn

    def _issue_refresh_token(
            self,
            user_id: int,
            family_id: str | None = None,
    ) -> str:

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(days=7)

        jti = str(uuid4())
        family_id = family_id or str(uuid4())

        token = self.create_refresh_token(
            {
                "sub": str(user_id),
                "jti": jti,
                "family_id": family_id,
            },
            expires_delta=timedelta(days=7),
        )

        self.refresh_repo.create(
            jti=jti,
            family_id=family_id,
            user_id=user_id,
            expires_at=expires_at,
        )

        return token

    def register_user(self, email: str, password: str):
        if self.user_repo.get_by_email(email):
            raise EmailAlreadyExistsError("Email already exists")

        hashed = self.hash_pw(password)
        new_user = self.user_repo.create(email, hashed)

        access_token = self.create_access_token(
            {"sub": str(new_user.id)},
            expires_delta=timedelta(minutes=15),
        )

        refresh_token = self._issue_refresh_token(new_user.id)

        self.refresh_repo.commit()

        return new_user, access_token, refresh_token

    def login_user(self, email: str, password: str):

        user = self.user_repo.get_by_email(email)

        stored_hash = (
            getattr(user, "hashedPassword", None)
            if user else None
        )

        if (
                not user
                or not stored_hash
                or not self.verify_pw(password, stored_hash)
        ):
            raise InvalidCredentialsError(
                "Invalid email or password"
            )

        access_token = self.create_access_token(
            {"sub": str(user.id)},
            expires_delta=timedelta(minutes=15),
        )

        refresh_token = self._issue_refresh_token(user.id)

        self.refresh_repo.commit()

        return user, access_token, refresh_token

    def refresh_access_token(self, refresh_token_str: str):
        if not refresh_token_str:
            raise InvalidTokenError("Refresh token is missing")
        try:
            payload = self.decode_jwt(refresh_token_str)

        except Exception as exc:
            raise InvalidTokenError(
                "Invalid or expired refresh token"
            ) from exc

        if payload.get("type") != "refresh":
            raise InvalidTokenError("Invalid token type")

        jti = payload.get("jti")
        family_id = payload.get("family_id")
        user_id = payload.get("sub")

        if not jti or not family_id or not user_id:
            raise InvalidTokenError("Invalid token payload")

        try:
            token_record = self.refresh_repo.get_by_jti_for_update(jti)

            if token_record is None:
                self.refresh_repo.rollback()
                raise InvalidTokenError("Refresh token not found")

            # Ein bereits verwendeter Token wurde erneut eingereicht.
            if token_record.revoked:
                self.refresh_repo.revoke_family(family_id)
                self.refresh_repo.commit()

                raise InvalidTokenError(
                    "Refresh token reuse detected. Session revoked."
                )

            # Datenbankeintrag und JWT müssen zusammenpassen.
            if (
                    token_record.family_id != family_id
                    or str(token_record.user_id) != str(user_id)
            ):
                self.refresh_repo.rollback()
                raise InvalidTokenError("Invalid refresh token")

            now = datetime.now(timezone.utc)

            expires_at = token_record.expires_at

            # PostgreSQL kann je nach Spaltentyp naive Werte liefern.
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)

            if expires_at <= now:
                token_record.revoked = True
                self.refresh_repo.commit()
                raise InvalidTokenError("Refresh token expired")

            user = self.user_repo.get_by_id(int(user_id))

            if not user:
                self.refresh_repo.revoke_family(family_id)
                self.refresh_repo.commit()
                raise InvalidTokenError("User no longer exists")

            # Alten Token ungültig machen.
            token_record.revoked = True

            # Neuen Token derselben Familie erstellen.
            new_refresh_token = self._issue_refresh_token(
                user_id=user.id,
                family_id=family_id,
            )

            new_access_token = self.create_access_token(
                {"sub": str(user.id)},
                expires_delta=timedelta(minutes=15),
            )

            # Beide Änderungen gemeinsam speichern.
            self.refresh_repo.commit()

            return new_access_token, new_refresh_token

        except InvalidTokenError:
            raise

        except Exception as exc:
            self.refresh_repo.rollback()
            raise InvalidTokenError(
                "Could not refresh session"
            ) from exc

    def logout(self, refresh_token_str: str | None):

        if not refresh_token_str:
            return

        try:
            payload = self.decode_jwt(refresh_token_str)

            if payload.get("type") != "refresh":
                return

            jti = payload.get("jti")
            family_id = payload.get("family_id")

            if not jti or not family_id:
                return

            token_record = self.refresh_repo.get_by_jti_for_update(jti)

            if token_record and token_record.family_id == family_id:
                self.refresh_repo.revoke_family(family_id)

            self.refresh_repo.commit()

        except Exception:
            self.refresh_repo.rollback()
            raise
