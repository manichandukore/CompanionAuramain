from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.user import User, Profile
from app.repositories.audit_repository import audit_repository
from app.repositories.user_repository import profile_repository
from app.schemas.user import (
    PreferencesSchema,
    PreferencesUpdateRequest,
    ProfileUpdateRequest,
    UserResponse,
)
from app.services.auth_service import format_user_response


class UserService:
    @staticmethod
    def get_me(current_user: User) -> UserResponse:
        """Retrieve profile and preferences of currently authenticated user."""
        return format_user_response(current_user)

    @staticmethod
    def update_me(db: Session, current_user: User, payload: ProfileUpdateRequest) -> UserResponse:
        """Update authenticated elder's profile details with ownership validation."""
        profile = current_user.profile
        if not profile:
            profile = Profile(
                user_id=current_user.id,
                full_name=payload.name or current_user.email.split("@")[0],
                age=payload.age or 65,
                gender=payload.gender or "Other",
                city=payload.city or "New Delhi",
            )
            db.add(profile)
            db.flush()

        # Update user-level fields if provided
        if payload.phone is not None:
            current_user.phone = payload.phone

        # Update profile fields
        if payload.name is not None:
            profile.full_name = payload.name
        if payload.age is not None:
            profile.age = payload.age
        if payload.gender is not None:
            profile.gender = payload.gender
        if payload.city is not None:
            profile.city = payload.city
        if payload.blood_group is not None:
            profile.blood_group = payload.blood_group

        if payload.caregiver_name is not None:
            profile.primary_caregiver_name = payload.caregiver_name
        if payload.caregiver_phone is not None:
            profile.primary_caregiver_phone = payload.caregiver_phone

        if payload.doctor_name is not None:
            profile.primary_doctor_name = payload.doctor_name
        if payload.doctor_phone is not None:
            profile.primary_doctor_phone = payload.doctor_phone
        if payload.doctor_clinic is not None:
            profile.primary_doctor_clinic = payload.doctor_clinic

        db.commit()
        db.refresh(current_user)

        audit_repository.log(
            db,
            action="PROFILE_UPDATED",
            entity_type="PROFILE",
            entity_id=profile.id,
            user_id=current_user.id,
            details=payload.model_dump(exclude_unset=True),
        )

        return format_user_response(current_user)

    @staticmethod
    def get_preferences(current_user: User) -> PreferencesSchema:
        """Retrieve accessibility and alert channel preferences."""
        return PreferencesSchema.from_profile(current_user.profile)

    @staticmethod
    def update_preferences(
        db: Session,
        current_user: User,
        payload: PreferencesUpdateRequest,
    ) -> PreferencesSchema:
        """Partial update of accessibility settings and notification channels."""
        prof = current_user.profile
        if not prof:
            prof = Profile(
                user_id=current_user.id,
                full_name=current_user.email.split("@")[0],
                age=65,
                gender="Other",
                city="New Delhi",
            )
            db.add(prof)
            db.flush()

        if payload.font_size is not None:
            if payload.font_size not in ("normal", "large", "extra-large"):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid font size. Must be 'normal', 'large', or 'extra-large'.",
                )
            prof.font_size = payload.font_size

        direct_fields = (
            "high_contrast",
            "voice_hints",
            "sms_notifications",
            "whatsapp_alerts",
            "email_summary",
            "caregiver_sync",
            "timezone",
            "wake_word_enabled",
            "wake_phrase",
            "auto_voice_response",
            "auto_submit_voice",
            "voice_silence_timeout_ms",
            "snooze_interval_minutes",
            "sound_notifications_enabled",
            "browser_notifications_enabled",
        )
        for field_name in direct_fields:
            val = getattr(payload, field_name)
            if val is not None:
                setattr(prof, field_name, val)

        db.commit()
        db.refresh(prof)

        audit_repository.log(
            db,
            action="PREFERENCES_UPDATED",
            entity_type="PREFERENCES",
            entity_id=prof.id,
            user_id=current_user.id,
            details=payload.model_dump(exclude_unset=True),
        )

        return PreferencesSchema.from_profile(prof)


user_service = UserService()

