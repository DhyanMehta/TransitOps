"""Pydantic schemas for trips."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_validator


class TripCreate(BaseModel):
    source: str
    destination: str
    vehicle_id: Optional[int] = None
    driver_id: Optional[int] = None
    cargo_weight_kg: Decimal


class TripUpdate(BaseModel):
    source: Optional[str] = None
    destination: Optional[str] = None
    vehicle_id: Optional[int] = None
    driver_id: Optional[int] = None
    cargo_weight_kg: Optional[Decimal] = None


class TripCompleteRequest(BaseModel):
    final_odometer_km: Decimal
    fuel_consumed_liters: Decimal
    fuel_cost: Decimal

    @field_validator("final_odometer_km")
    @classmethod
    def odometer_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("final_odometer_km must be positive")
        return v

    @field_validator("fuel_consumed_liters")
    @classmethod
    def fuel_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("fuel_consumed_liters must be positive")
        return v

    @field_validator("fuel_cost")
    @classmethod
    def cost_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("fuel_cost must be positive")
        return v


class TripResponse(BaseModel):
    id: int
    trip_code: str
    source: str
    destination: str
    vehicle_id: Optional[int]
    driver_id: Optional[int]
    cargo_weight_kg: float
    start_odometer_km: Optional[float]
    final_odometer_km: Optional[float]
    distance_km: Optional[float]
    fuel_consumed_liters: Optional[float]
    revenue: Optional[float]
    status: str
    dispatched_at: Optional[datetime]
    completed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    created_by: Optional[int]
    created_at: datetime
    updated_at: datetime
    # Optional enrichment
    vehicle_name: Optional[str] = None
    driver_name: Optional[str] = None

    model_config = {"from_attributes": True}


class TripListResponse(BaseModel):
    trips: List[TripResponse]
    total: int
