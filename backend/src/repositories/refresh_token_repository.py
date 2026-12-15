
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from models.refresh_token_model import RefreshToken


class RefreshTokenRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        jti: str,
        family_id: str,
        user_id: int,
        expires_at: datetime,
    ):
        token = RefreshToken(
            jti=jti,
            family_id=family_id,
            user_id=user_id,
            expires_at=expires_at,
            revoked=False,
        )

        self.db.add(token)
        self.db.flush()

        return token

    def get_by_jti_for_update(self, jti: str):
        return (
            self.db.query(RefreshToken)
            .filter(RefreshToken.jti == jti)
            .with_for_update()
            .first()
        )

    def revoke_family(self, family_id: str):
        tokens = (
            self.db.query(RefreshToken)
            .filter(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked.is_(False),
            )
            .all()
        )

        for token in tokens:
            token.revoked = True

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()
