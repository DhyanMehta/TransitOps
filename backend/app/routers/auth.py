from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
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
from app.services import auth_service


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=SignupResponse)
async def signup(
    payload: SignupRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
) -> SignupResponse:
    return await auth_service.signup(session, payload, background_tasks)


@router.post("/verify-otp", response_model=TokenResponse)
async def verify_otp(
    payload: VerifyOtpRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    return await auth_service.verify_otp(session, payload)


@router.post("/resend-otp", response_model=ResendOtpResponse)
async def resend_otp(
    payload: ResendOtpRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
) -> ResendOtpResponse:
    return await auth_service.resend_otp(session, payload, background_tasks)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    return await auth_service.login(session, payload)


@router.get("/me", response_model=UserResponse)
async def read_current_user(
    current_user: UserResponse = Depends(auth_service.get_current_user),
) -> UserResponse:
    return current_user
