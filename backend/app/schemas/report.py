"""Pydantic schemas for reports/analytics endpoints."""
from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class ReportSummary(BaseModel):
    avg_fuel_efficiency: Optional[float]  # km/liter across all completed trips
    fleet_utilization_pct: Optional[float]
    total_operational_cost: float
    avg_vehicle_roi: Optional[float]


class MonthlyRevenueItem(BaseModel):
    month: str  # YYYY-MM
    revenue: float


class MonthlyRevenueResponse(BaseModel):
    data: List[MonthlyRevenueItem]


class CostliestVehicle(BaseModel):
    vehicle_id: int
    registration_number: str
    name_model: str
    fuel_cost: float
    maintenance_cost: float
    total_cost: float


class CostliestVehiclesResponse(BaseModel):
    vehicles: List[CostliestVehicle]
