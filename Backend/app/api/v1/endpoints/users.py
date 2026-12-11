from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import (
    PreferencesSchema,
    PreferencesUpdateRequest,
    ProfileUpdateRequest,
    UserResponse,
)
from app.services.user_service import user_service

router = APIRouter()


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_my_profile(current_user: User = Depends(get_current_user)):
    """Retrieve authenticated senior's profile, clinical contacts, and preferences."""
    return user_service.get_me(current_user)


@router.patch("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def patch_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Partially update authenticated senior's profile details with ownership validation."""
    return user_service.update_me(db, current_user, payload)


@router.get("/me/preferences", response_model=PreferencesSchema, status_code=status.HTTP_200_OK)
def get_my_preferences(current_user: User = Depends(get_current_user)):
    """Retrieve accessibility options and notification preferences for current elder."""
    return user_service.get_preferences(current_user)


@router.patch("/me/preferences", response_model=PreferencesSchema, status_code=status.HTTP_200_OK)
def patch_my_preferences(
    payload: PreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Partially update accessibility options (font size, contrast, voice hints) with ownership validation."""
    return user_service.update_preferences(db, current_user, payload)
