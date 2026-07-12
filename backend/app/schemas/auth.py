"""Pydantic schemas for auth endpoints."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserBrief


class UserBrief(BaseModel):
    id: int
    name: str
    email: str
    role_id: int
    role_name: str
    status: str

    model_config = {"from_attributes": True}


class MeResponse(BaseModel):
    id: int
    name: str
    email: str
    role_id: int
    role_name: str
    status: str
    permissions: Dict[str, str]  # module -> access_level
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# Fix forward reference
LoginResponse.model_rebuild()
