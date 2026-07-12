from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import BackgroundTasks, Depends, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ForbiddenError, ValidationError
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.repositories import user as user_repository
from app.schemas.auth import (
    LoginRequest,
    ResendOtpRequest,
    ResendOtpResponse,
    SignupRequest,
    SignupResponse,
    TokenResponse,
    UserResponse,
    VerifyOtpRequest,
)
from app.services.email_service import send_otp_email

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)

OTP_EXPIRE_MINUTES = 10
OTP_LENGTH = 6


def generate_otp() -> str:
    return "".join(str(secrets.randbelow(10)) for _ in range(OTP_LENGTH))


def _otp_expires_at() -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRE_MINUTES)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        is_verified=user.is_verified,
    )


def _queue_otp_email(background_tasks: BackgroundTasks, email: str, otp_code: str) -> None:
    settings = get_settings()
    if settings.DEBUG or not settings.SMTP_HOST:
        print(f"[DEV] OTP for {email}: {otp_code}", flush=True)
        logger.info("dev_otp", extra={"email": email, "otp": otp_code})
    background_tasks.add_task(send_otp_email, email, otp_code)


async def signup(
    session: AsyncSession,
    payload: SignupRequest,
    background_tasks: BackgroundTasks,
) -> SignupResponse:
    existing_user = await user_repository.get_user_by_email(session, payload.email)
    if existing_user is not None and existing_user.is_verified:
        raise ValidationError("An account with this email is already registered.")

    otp_code = generate_otp()
    otp_expires_at = _otp_expires_at()
    password_hash = hash_password(payload.password)

    if existing_user is not None:
        await user_repository.update_unverified_user(
            session,
            existing_user,
            first_name=payload.first_name,
            last_name=payload.last_name,
            password_hash=password_hash,
            otp_code=otp_code,
            otp_expires_at=otp_expires_at,
        )
    else:
        await user_repository.create_user(
            session,
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=payload.email,
            password_hash=password_hash,
            otp_code=otp_code,
            otp_expires_at=otp_expires_at,
        )

    _queue_otp_email(background_tasks, payload.email, otp_code)
    return SignupResponse(message="Verification code sent. Please check your email.")


async def verify_otp(session: AsyncSession, payload: VerifyOtpRequest) -> TokenResponse:
    user = await user_repository.get_user_by_email(session, payload.email)
    if user is None:
        raise ValidationError("Invalid verification code.")

    if user.is_verified:
        raise ValidationError("This account is already verified. Please log in.")

    if user.otp_code is None or user.otp_expires_at is None:
        raise ValidationError("No verification code found. Please request a new one.")

    now = datetime.now(timezone.utc)
    expires_at = user.otp_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if now > expires_at:
        raise ValidationError("Verification code has expired. Please request a new one.")

    if user.otp_code != payload.otp:
        raise ValidationError("Invalid verification code.")

    verified_user = await user_repository.verify_user(session, user)
    access_token = create_access_token(subject=str(verified_user.id))
    return TokenResponse(access_token=access_token, user=_to_user_response(verified_user))


async def login(session: AsyncSession, payload: LoginRequest) -> TokenResponse:
    user = await user_repository.get_user_by_email(session, payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")

    if not user.is_verified:
        raise ForbiddenError("Please verify your email before logging in.")

    access_token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=access_token, user=_to_user_response(user))


async def resend_otp(
    session: AsyncSession,
    payload: ResendOtpRequest,
    background_tasks: BackgroundTasks,
) -> ResendOtpResponse:
    user = await user_repository.get_user_by_email(session, payload.email)
    if user is None:
        raise ValidationError("No account found for this email. Please sign up first.")

    if user.is_verified:
        raise ValidationError("This account is already verified. Please log in.")

    otp_code = generate_otp()
    otp_expires_at = _otp_expires_at()
    await user_repository.update_user_otp(
        session,
        user,
        otp_code=otp_code,
        otp_expires_at=otp_expires_at,
    )

    _queue_otp_email(background_tasks, payload.email, otp_code)
    return ResendOtpResponse(message="A new verification code has been sent.")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Missing bearer token.")

    token_payload = decode_access_token(credentials.credentials)
    subject = token_payload.get("sub")
    if not subject:
        raise AuthenticationError("Token subject is missing.")

    try:
        user_id = UUID(str(subject))
    except ValueError as exc:
        raise AuthenticationError("Token subject is invalid.") from exc

    user = await user_repository.get_user_by_id(session, user_id)
    if user is None:
        raise AuthenticationError("User no longer exists.")

    return _to_user_response(user)
