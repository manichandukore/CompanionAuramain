from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from app.core.security import hash_token
from app.models.auth import RefreshToken, PasswordResetToken


class AuthRepository:
    @staticmethod
    def create_refresh_token(db: Session, user_id: str, raw_token: str, expires_at: datetime) -> RefreshToken:
        token_hash = hash_token(raw_token)
        db_token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            is_revoked=False,
        )
        db.add(db_token)
        db.commit()
        db.refresh(db_token)
        return db_token

    @staticmethod
    def get_valid_refresh_token(db: Session, raw_token: str) -> Optional[RefreshToken]:
        token_hash = hash_token(raw_token)
        now = datetime.now(timezone.utc)
        return db.query(RefreshToken).filter(
            RefreshToken.token_hash == token_hash,
            RefreshToken.is_revoked.is_(False),
            RefreshToken.expires_at > now,
        ).first()

    @staticmethod
    def revoke_refresh_token(db: Session, raw_token: str) -> bool:
        token_hash = hash_token(raw_token)
        db_token = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if db_token:
            db_token.is_revoked = True
            db.commit()
            return True
        return False

    @staticmethod
    def revoke_all_user_tokens(db: Session, user_id: str) -> None:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked.is_(False),
        ).update({"is_revoked": True})
        db.commit()

    @staticmethod
    def create_password_reset_token(db: Session, user_id: str, raw_token: str, expires_at: datetime) -> PasswordResetToken:
        token_hash = hash_token(raw_token)
        reset_token = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            is_used=False,
        )
        db.add(reset_token)
        db.commit()
        db.refresh(reset_token)
        return reset_token

    @staticmethod
    def get_valid_password_reset_token(db: Session, raw_token: str) -> Optional[PasswordResetToken]:
        token_hash = hash_token(raw_token)
        now = datetime.now(timezone.utc)
        return db.query(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.is_used.is_(False),
            PasswordResetToken.expires_at > now,
        ).first()

    @staticmethod
    def mark_password_reset_used(db: Session, reset_record: PasswordResetToken) -> None:
        reset_record.is_used = True
        db.commit()


auth_repository = AuthRepository()

