from typing import Any, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.user import User, Profile
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User, Any, Any]):
    def __init__(self):
        super().__init__(User)

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email.ilike(email.strip())).first()

    def get_by_phone(self, db: Session, phone: str) -> Optional[User]:
        return db.query(User).filter(User.phone == phone.strip()).first()

    def get_by_identifier(self, db: Session, identifier: str) -> Optional[User]:
        ident = identifier.strip()
        return db.query(User).filter(
            or_(User.email.ilike(ident), User.phone == ident)
        ).first()


class ProfileRepository(BaseRepository[Profile, Any, Any]):
    def __init__(self):
        super().__init__(Profile)

    def get_by_user_id(self, db: Session, user_id: str) -> Optional[Profile]:
        return db.query(Profile).filter(Profile.user_id == user_id).first()


user_repository = UserRepository()
profile_repository = ProfileRepository()

