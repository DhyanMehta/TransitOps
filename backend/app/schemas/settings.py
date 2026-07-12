"""Pydantic schemas for settings and role_permissions."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class SettingsResponse(BaseModel):
    id: int
    depot_name: str
    currency: str
    distance_unit: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class SettingsUpdate(BaseModel):
    depot_name: Optional[str] = None
    currency: Optional[str] = None
    distance_unit: Optional[str] = None


class RolePermissionItem(BaseModel):
    module: str
    access_level: str

    model_config = {"from_attributes": True}


class RolePermissionGroup(BaseModel):
    role_id: int
    role_name: str
    permissions: List[RolePermissionItem]


class RolePermissionGrid(BaseModel):
    roles: List[RolePermissionGroup]
