"""
Auth router — login, logout, me.
No signup endpoint (RULES.md rule 2, ENDPOINTS.md §1).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.dependencies import get_current_user
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, MeResponse, UserBrief

router = APIRouter(prefix="/api/auth", tags=["Auth"])
settings = get_settings()


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """
    ENDPOINTS.md §1:
    1. Check locked_until BEFORE checking password.
    2. On wrong password: increment failed_login_attempts; at 5 → lock 15 min.
    3. On success: reset failed_login_attempts, return JWT with user_id + role_id.
    """
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    # Check lockout FIRST
    if user.locked_until and user.locked_until > datetime.utcnow():
        remaining = (user.locked_until - datetime.utcnow()).seconds // 60
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=f"Account is locked. Try again in {remaining + 1} minute(s).",
        )

    # Check account status
    if user.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive.",
        )

    # Check password
    if not verify_password(body.password, user.password_hash):
        user.failed_login_attempts += 1

        if user.failed_login_attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = datetime.utcnow() + timedelta(
                minutes=settings.LOCKOUT_DURATION_MINUTES
            )

        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    # Success — reset failed attempts
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()

    # Load role name
    role_result = await db.execute(select(Role).where(Role.id == user.role_id))
    role = role_result.scalar_one()

    token = create_access_token({"user_id": user.id, "role_id": user.role_id})

    return LoginResponse(
        access_token=token,
        user=UserBrief(
            id=user.id,
            name=user.name,
            email=user.email,
            role_id=user.role_id,
            role_name=role.name,
            status=user.status,
        ),
    )


@router.post("/logout")
async def logout():
    """
    Stateless JWT — client discards the token.
    Endpoint exists so the frontend has something to call.
    """
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=MeResponse)
async def me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns user profile + role name + permissions map.
    """
    role_result = await db.execute(select(Role).where(Role.id == current_user.role_id))
    role = role_result.scalar_one()

    perm_result = await db.execute(
        select(RolePermission).where(RolePermission.role_id == current_user.role_id)
    )
    perms = perm_result.scalars().all()
    permissions = {p.module: p.access_level for p in perms}

    return MeResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role_id=current_user.role_id,
        role_name=role.name,
        status=current_user.status,
        permissions=permissions,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )
