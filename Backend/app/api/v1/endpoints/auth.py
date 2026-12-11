from typing import Optional
from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    RefreshResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import auth_service, format_user_response

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """
    Register a new senior citizen account.
    Issues a short-lived access token and sets a secure HttpOnly refresh token cookie.
    """
    user, access_token, refresh_token = auth_service.register(db, payload)

    # Set secure HttpOnly cookie for refresh token
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=format_user_response(user),
        token=access_token,
    )


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """
    Authenticate senior user by registered email or mobile phone.
    Rate-limited per client IP and identifier to mitigate brute force attacks.
    Sets secure HttpOnly refresh token cookie.
    """
    client_ip = get_client_ip(request)
    user, access_token, refresh_token = auth_service.login(db, payload, client_ip)

    # Set secure HttpOnly cookie for refresh token
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=format_user_response(user),
        token=access_token,
    )


@router.post("/refresh", response_model=RefreshResponse, status_code=status.HTTP_200_OK)
def refresh_token(
    request: Request,
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    senior_sathi_refresh_token: Optional[str] = Cookie(None),
    db: Session = Depends(get_db),
):
    """
    Rotate and issue a new access token using an HttpOnly refresh cookie (or body fallback).
    Enforces automatic refresh token rotation and revocation.
    """
    raw_token = (
        senior_sathi_refresh_token
        or request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
        or (body.refresh_token if body else None)
    )

    new_access_token, new_refresh_token = auth_service.refresh(db, raw_token)

    # Rotate HttpOnly cookie
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=new_refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
    )

    return RefreshResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def logout(
    request: Request,
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    senior_sathi_refresh_token: Optional[str] = Cookie(None),
    db: Session = Depends(get_db),
):
    """
    Terminate session: revokes refresh token in database and clears HttpOnly cookie.
    """
    raw_token = (
        senior_sathi_refresh_token
        or request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
        or (body.refresh_token if body else None)
    )
    auth_service.logout(db, raw_token, None)

    # Clear HttpOnly cookie
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        path="/",
    )

    return MessageResponse(
        success=True,
        message="Session terminated successfully.",
    )


@router.post("/forgot-password", response_model=ForgotPasswordResponse, status_code=status.HTTP_200_OK)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Initiate password reset flow.
    Development delivery mechanism: returns debugResetToken strictly in development mode.
    Never exposes reset tokens in production.
    """
    client_ip = get_client_ip(request)
    return auth_service.forgot_password(db, payload, client_ip)


@router.post("/reset-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    """
    Confirm password reset with cryptographically verified token.
    Invalidates all prior active refresh tokens upon completion.
    """
    auth_service.reset_password(db, payload)
    return MessageResponse(
        success=True,
        message="Account password has been successfully reset. Please sign in with your new credentials.",
    )


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_auth_me(current_user: User = Depends(get_current_user)):
    """Backwards-compatible endpoint for existing frontend authService.getCurrentUser()."""
    return format_user_response(current_user)
