"""Pydantic schemas for maintenance logs."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class MaintenanceCreate(BaseModel):
    vehicle_id: int
    service_type: str
    description: Optional[str] = None
    cost: Decimal = Decimal("0")
    service_date: Optional[date] = None


class MaintenanceResponse(BaseModel):
    id: int
    vehicle_id: int
    service_type: str
    description: Optional[str]
    cost: float
    status: str
    service_date: date
    closed_at: Optional[datetime]
    created_at: datetime
    # Optional enrichment
    vehicle_name: Optional[str] = None

    model_config = {"from_attributes": True}


class MaintenanceListResponse(BaseModel):
    records: List[MaintenanceResponse]
    total: int
