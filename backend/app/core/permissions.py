"""
Shared RBAC dependency.

Reads permissions from the role_permissions table — never hardcodes
role names or if/else checks. Every protected router uses this to gate access.
"""
from __future__ import annotations

from enum import Enum

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.role_permission import RolePermission


class AccessLevel(str, Enum):
    NONE = "None"
    VIEW = "View"
    EDIT = "Edit"


# Ordered by privilege so we can do >= comparisons
_ACCESS_RANK = {AccessLevel.NONE: 0, AccessLevel.VIEW: 1, AccessLevel.EDIT: 2}


def require_permission(module: str, min_level: AccessLevel = AccessLevel.VIEW):
    """
    Returns a FastAPI dependency that checks if the current user's role
    has at least `min_level` access to `module`.

    Usage in a router:
        @router.get("/vehicles",
            dependencies=[Depends(require_permission("Fleet"))])

    Or as a parameter dependency:
        current_user: User = Depends(require_permission("Fleet", AccessLevel.EDIT))
    """
    from app.dependencies import get_current_user  # deferred import to break circular

    async def _check(
        current_user=Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ):
        role_id = current_user.role_id

        result = await db.execute(
            select(RolePermission.access_level).where(
                RolePermission.role_id == role_id,
                RolePermission.module == module,
            )
        )
        row = result.scalar_one_or_none()

        if row is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No permission record found for this role on module '{module}'.",
            )

        actual_level = AccessLevel(row)
        if _ACCESS_RANK[actual_level] < _ACCESS_RANK[min_level]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions on module '{module}'. "
                f"Required: {min_level.value}, your level: {actual_level.value}.",
            )

        return current_user

    return _check
