"""Pydantic schemas for fuel logs and expenses."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


# --- Fuel Logs ---

class FuelLogCreate(BaseModel):
    vehicle_id: int
    trip_id: Optional[int] = None
    liters: Decimal
    cost: Decimal
    log_date: Optional[date] = None


class FuelLogResponse(BaseModel):
    id: int
    vehicle_id: int
    trip_id: Optional[int]
    liters: float
    cost: float
    log_date: date
    created_at: datetime
    # Optional enrichment
    vehicle_name: Optional[str] = None

    model_config = {"from_attributes": True}


class FuelLogListResponse(BaseModel):
    fuel_logs: List[FuelLogResponse]
    total: int


# --- Expenses ---

class ExpenseCreate(BaseModel):
    trip_id: Optional[int] = None
    vehicle_id: int
    type: str  # 'Toll' or 'Other'
    amount: Decimal
    expense_date: Optional[date] = None
    description: Optional[str] = None


class ExpenseResponse(BaseModel):
    id: int
    trip_id: Optional[int]
    vehicle_id: int
    type: str
    amount: float
    expense_date: date
    description: Optional[str]
    created_at: datetime
    # Optional enrichment
    vehicle_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ExpenseListResponse(BaseModel):
    expenses: List[ExpenseResponse]
    total: int
