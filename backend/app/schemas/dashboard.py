"""Pydantic schemas for dashboard endpoints."""
from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from pydantic import BaseModel


class KPIResponse(BaseModel):
    active_vehicles: int
    available_vehicles: int
    in_maintenance_vehicles: int
    on_trip_vehicles: int
    retired_vehicles: int
    active_trips: int  # Dispatched
    pending_trips: int  # Draft
    drivers_on_duty: int  # On Trip
    fleet_utilization_pct: Optional[float]  # (On Trip / non-Retired) * 100


class VehicleStatusCount(BaseModel):
    status: str
    count: int


class VehicleStatusSummary(BaseModel):
    statuses: List[VehicleStatusCount]
