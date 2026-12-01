from sqlalchemy.orm import Session


class UserRepository:
    def __init__(self, db: Session, user_model):
        self.db = db
        self.user_model = user_model

    def get_by_email(self, email: str):
        return self.db.query(self.user_model).filter(self.user_model.email == email).first()

    def get_by_id(self, user_id: int):
        return self.db.query(self.user_model).filter(self.user_model.id == user_id).first()

    def create(self, email: str, hashed_password: str, is_admin: bool = False):
        user = self.user_model(
            email=email,
            hashedPassword=hashed_password,
            isAdmin=is_admin,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
