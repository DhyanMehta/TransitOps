"""Pydantic schemas for vehicles."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_validator


class VehicleCreate(BaseModel):
    registration_number: str
    name_model: str
    type: str
    max_load_capacity_kg: Decimal
    initial_odometer_km: Decimal = Decimal("0")
    acquisition_cost: Decimal
    rate_per_km: Decimal = Decimal("0")
    region: Optional[str] = None

    @field_validator("acquisition_cost")
    @classmethod
    def acquisition_cost_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("acquisition_cost must be greater than 0")
        return v

    @field_validator("max_load_capacity_kg")
    @classmethod
    def capacity_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("max_load_capacity_kg must be greater than 0")
        return v

    @field_validator("rate_per_km")
    @classmethod
    def rate_non_negative(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("rate_per_km must be >= 0")
        return v


class VehicleUpdate(BaseModel):
    name_model: Optional[str] = None
    type: Optional[str] = None
    max_load_capacity_kg: Optional[Decimal] = None
    acquisition_cost: Optional[Decimal] = None
    rate_per_km: Optional[Decimal] = None
    region: Optional[str] = None

    @field_validator("acquisition_cost")
    @classmethod
    def acquisition_cost_positive(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v <= 0:
            raise ValueError("acquisition_cost must be greater than 0")
        return v

    @field_validator("max_load_capacity_kg")
    @classmethod
    def capacity_positive(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v <= 0:
            raise ValueError("max_load_capacity_kg must be greater than 0")
        return v

    @field_validator("rate_per_km")
    @classmethod
    def rate_non_negative(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v < 0:
            raise ValueError("rate_per_km must be >= 0")
        return v


class VehicleResponse(BaseModel):
    id: int
    registration_number: str
    name_model: str
    type: str
    max_load_capacity_kg: float
    initial_odometer_km: float
    current_odometer_km: float  # computed live, not from DB column
    acquisition_cost: float
    rate_per_km: float
    region: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VehicleListResponse(BaseModel):
    vehicles: List[VehicleResponse]
    total: int


class VehicleReportResponse(BaseModel):
    vehicle_id: int
    operational_cost: float
    roi: float
    fuel_efficiency: float
