"""
Settings router — GET/PUT settings + read-only role permissions grid.
No PUT/PATCH for role_permissions — ever (RULES.md rule 3, ENDPOINTS.md §2).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import AccessLevel, require_permission
from app.dependencies import get_current_user
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.settings import Settings
from app.models.user import User
from app.schemas.settings import (
    RolePermissionGrid,
    RolePermissionGroup,
    RolePermissionItem,
    SettingsResponse,
    SettingsUpdate,
)

router = APIRouter(prefix="/api", tags=["Settings"])


@router.get("/settings", response_model=SettingsResponse)
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns the single settings row."""
    result = await db.execute(select(Settings))
    settings_row = result.scalar_one_or_none()
    if settings_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Settings not found. Run the seed script first.",
        )
    return settings_row


@router.put("/settings", response_model=SettingsResponse)
async def update_settings(
    body: SettingsUpdate,
    current_user: User = Depends(require_permission("Settings", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Updates depot name / currency / distance unit."""
    result = await db.execute(select(Settings))
    settings_row = result.scalar_one_or_none()
    if settings_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Settings not found.",
        )

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(settings_row, field, value)

    await db.commit()
    await db.refresh(settings_row)
    return settings_row


@router.get("/roles/permissions", response_model=RolePermissionGrid)
async def get_role_permissions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns the full fixed role × module permission grid (read-only)."""
    roles_result = await db.execute(select(Role).order_by(Role.id))
    roles = roles_result.scalars().all()

    groups = []
    for role in roles:
        perm_result = await db.execute(
            select(RolePermission)
            .where(RolePermission.role_id == role.id)
            .order_by(RolePermission.module)
        )
        perms = perm_result.scalars().all()

        groups.append(
            RolePermissionGroup(
                role_id=role.id,
                role_name=role.name,
                permissions=[
                    RolePermissionItem(module=p.module, access_level=p.access_level)
                    for p in perms
                ],
            )
        )

    return RolePermissionGrid(roles=groups)
