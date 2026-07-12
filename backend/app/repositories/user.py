from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == normalize_email(email)))
    return result.scalar_one_or_none()


async def get_user_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def create_user(
    session: AsyncSession,
    *,
    first_name: str,
    last_name: str,
    email: str,
    password_hash: str,
    otp_code: str,
    otp_expires_at: datetime,
) -> User:
    user = User(
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        email=normalize_email(email),
        password_hash=password_hash,
        is_verified=False,
        otp_code=otp_code,
        otp_expires_at=otp_expires_at,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def update_unverified_user(
    session: AsyncSession,
    user: User,
    *,
    first_name: str,
    last_name: str,
    password_hash: str,
    otp_code: str,
    otp_expires_at: datetime,
) -> User:
    user.first_name = first_name.strip()
    user.last_name = last_name.strip()
    user.password_hash = password_hash
    user.otp_code = otp_code
    user.otp_expires_at = otp_expires_at
    await session.commit()
    await session.refresh(user)
    return user


async def update_user_otp(
    session: AsyncSession,
    user: User,
    *,
    otp_code: str,
    otp_expires_at: datetime,
) -> User:
    user.otp_code = otp_code
    user.otp_expires_at = otp_expires_at
    await session.commit()
    await session.refresh(user)
    return user


async def verify_user(session: AsyncSession, user: User) -> User:
    user.is_verified = True
    user.otp_code = None
    user.otp_expires_at = None
    await session.commit()
    await session.refresh(user)
    return user
