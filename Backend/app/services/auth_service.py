from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_secure_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User, Profile
from app.repositories.auth_repository import auth_repository
from app.repositories.audit_repository import audit_repository
from app.repositories.user_repository import user_repository, profile_repository
from app.schemas.user import (
    CaregiverSummary,
    DoctorSummary,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    PreferencesSchema,
    RegisterRequest,
    ResetPasswordRequest,
    UserResponse,
)


def format_user_response(user: User) -> UserResponse:
    """Transform User and Profile ORM entities into client-facing UserResponse."""
    prof = user.profile

    caregiver = None
    if prof and prof.primary_caregiver_name:
        caregiver = CaregiverSummary(
            name=prof.primary_caregiver_name,
            relationship=prof.primary_caregiver_relation or "Family Member",
            phone=prof.primary_caregiver_phone or "",
            status="active",
        )

    doctor = None
    if prof and prof.primary_doctor_name:
        doctor = DoctorSummary(
            name=prof.primary_doctor_name,
            specialty="Senior Geriatrician & Cardiologist",
            clinic=prof.primary_doctor_clinic or "Example Clinic",
            phone=prof.primary_doctor_phone or "",
        )

    if prof:
        prefs = PreferencesSchema.from_profile(prof)
        full_name = prof.full_name
        age = prof.age
        gender = prof.gender
        city = prof.city
        blood_group = prof.blood_group
    else:
        prefs = PreferencesSchema()
        full_name = user.email.split("@")[0].title()
        age = 65
        gender = "Other"
        city = "New Delhi"
        blood_group = "B+"

    return UserResponse(
        id=user.id,
        name=full_name,
        email=user.email,
        phone=user.phone,
        age=age,
        gender=gender,
        city=city,
        blood_group=blood_group,
        primary_caregiver=caregiver,
        primary_doctor=doctor,
        preferences=prefs,
    )


class AuthService:
    @staticmethod
    def register(db: Session, payload: RegisterRequest) -> Tuple[User, str, str]:
        """Register a new senior patient, profile, and initial credentials."""
        # 1. Uniqueness checks
        if user_repository.get_by_email(db, payload.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email address already exists.",
            )
        if user_repository.get_by_phone(db, payload.phone):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this phone number already exists.",
            )

        # 2. Create User
        user = User(
            email=payload.email,
            phone=payload.phone,
            hashed_password=get_password_hash(payload.password),
            is_active=True,
            is_verified=False,
            role="patient",
        )
        db.add(user)
        db.flush()

        # 3. Create Profile
        profile = Profile(
            user_id=user.id,
            full_name=payload.name,
            age=payload.age,
            gender=payload.gender,
            city=payload.city,
            blood_group="B+",
            primary_caregiver_name=payload.caregiver_name,
            primary_caregiver_phone=payload.caregiver_phone,
            primary_caregiver_relation="Family Member",
            primary_doctor_name="Dr. Example",
            primary_doctor_phone="+91 00000 00003",
            primary_doctor_clinic="Example Clinic",
            font_size="normal",
            high_contrast=False,
            voice_hints=True,
            sms_notifications=True,
            whatsapp_alerts=True,
            email_summary=True,
            caregiver_sync=True,
        )
        db.add(profile)
        db.commit()
        db.refresh(user)

        # 4. Generate Auth Tokens
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)
        refresh_expires = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        auth_repository.create_refresh_token(db, user.id, refresh_token, refresh_expires)

        # 5. Audit Log
        audit_repository.log(
            db,
            action="USER_REGISTERED",
            entity_type="USER",
            entity_id=user.id,
            user_id=user.id,
            details={"email": user.email, "name": payload.name},
        )

        return user, access_token, refresh_token

    @staticmethod
    def login(db: Session, payload: LoginRequest, client_ip: str) -> Tuple[User, str, str]:
        """Authenticate senior via email or phone with rate limiting."""
        rate_key = f"login:{client_ip}:{payload.identifier.strip().lower()}"
        auth_rate_limiter.check(rate_key)

        user = user_repository.get_by_identifier(db, payload.identifier)
        if not user or not verify_password(payload.password, user.hashed_password):
            auth_rate_limiter.record_attempt(rate_key)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials. Please verify your email/phone and password.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive. Please contact family caregiver or support.",
            )

        # Successful login resets the rate limiter
        auth_rate_limiter.reset(rate_key)

        # Generate tokens
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)
        refresh_expires = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        auth_repository.create_refresh_token(db, user.id, refresh_token, refresh_expires)

        # Audit Log
        audit_repository.log(
            db,
            action="USER_LOGIN",
            entity_type="USER",
            entity_id=user.id,
            user_id=user.id,
            ip_address=client_ip,
        )

        return user, access_token, refresh_token

    @staticmethod
    def refresh(db: Session, raw_token: Optional[str]) -> Tuple[str, str]:
        """Validate and rotate refresh token."""
        if not raw_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token required.",
            )

        payload = decode_token(raw_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        user_id = payload.get("sub")
        valid_db_token = auth_repository.get_valid_refresh_token(db, raw_token)
        if not valid_db_token or valid_db_token.user_id != user_id:
            # Token reuse or revoked token detected: revoke all user tokens for security
            if user_id:
                auth_repository.revoke_all_user_tokens(db, user_id)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked or expired.",
            )

        # Rotate refresh token: revoke current token
        auth_repository.revoke_refresh_token(db, raw_token)

        # Issue new pair
        new_access_token = create_access_token(user_id)
        new_refresh_token = create_refresh_token(user_id)
        new_expires = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        auth_repository.create_refresh_token(db, user_id, new_refresh_token, new_expires)

        return new_access_token, new_refresh_token

    @staticmethod
    def logout(db: Session, raw_token: Optional[str], user_id: Optional[str]) -> None:
        """Revoke refresh token and terminate active session."""
        if raw_token:
            auth_repository.revoke_refresh_token(db, raw_token)
        if user_id:
            audit_repository.log(
                db,
                action="USER_LOGOUT",
                entity_type="USER",
                entity_id=user_id,
                user_id=user_id,
            )

    @staticmethod
    def forgot_password(db: Session, payload: ForgotPasswordRequest, client_ip: str) -> ForgotPasswordResponse:
        """Dispatch password reset verification code; returns debug token in dev mode only."""
        rate_key = f"forgot:{client_ip}:{payload.identifier.strip().lower()}"
        auth_rate_limiter.check(rate_key, max_attempts=5, window_seconds=300)

        user = user_repository.get_by_identifier(db, payload.identifier)
        debug_token: Optional[str] = None

        if user:
            raw_token = generate_secure_token(24)
            expires = datetime.now(timezone.utc) + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)
            auth_repository.create_password_reset_token(db, user.id, raw_token, expires)

            audit_repository.log(
                db,
                action="PASSWORD_RESET_REQUESTED",
                entity_type="USER",
                entity_id=user.id,
                user_id=user.id,
            )

            # In development/test mode only: populate debugResetToken so manual/automated tests can verify
            if settings.APP_ENV in ("development", "test") and settings.DEBUG:
                debug_token = raw_token

        return ForgotPasswordResponse(
            success=True,
            message=f"If an account exists for {payload.identifier}, password reset instructions have been dispatched.",
            debug_reset_token=debug_token,
        )

    @staticmethod
    def reset_password(db: Session, payload: ResetPasswordRequest) -> None:
        """Validate reset token and update account password."""
        token_record = auth_repository.get_valid_password_reset_token(db, payload.token)
        if not token_record:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid, expired, or already used password reset token.",
            )

        user = user_repository.get(db, token_record.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User account no longer exists.",
            )

        # Update password
        user.hashed_password = get_password_hash(payload.new_password)
        auth_repository.mark_password_reset_used(db, token_record)

        # Revoke all existing sessions for security
        auth_repository.revoke_all_user_tokens(db, user.id)

        audit_repository.log(
            db,
            action="PASSWORD_RESET_COMPLETED",
            entity_type="USER",
            entity_id=user.id,
            user_id=user.id,
        )


auth_service = AuthService()
