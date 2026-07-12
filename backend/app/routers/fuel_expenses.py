"""
Fuel & Expenses router — fuel-logs + expenses CRUD.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import AccessLevel, require_permission
from app.dependencies import get_current_user
from app.models.expense import Expense
from app.models.fuel_log import FuelLog
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.fuel_expense import (
    ExpenseCreate,
    ExpenseListResponse,
    ExpenseResponse,
    FuelLogCreate,
    FuelLogListResponse,
    FuelLogResponse,
)

router = APIRouter(prefix="/api", tags=["Fuel & Expenses"])


# ─── Fuel Logs ──────────────────────────────────────────

@router.get("/fuel-logs", response_model=FuelLogListResponse)
async def list_fuel_logs(
    vehicle_id: int | None = None,
    trip_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List fuel entries."""
    query = select(FuelLog)

    if vehicle_id:
        query = query.where(FuelLog.vehicle_id == vehicle_id)
    if trip_id:
        query = query.where(FuelLog.trip_id == trip_id)

    query = query.order_by(FuelLog.id.desc())
    result = await db.execute(query)
    logs = result.scalars().all()

    responses = []
    for log in logs:
        v_result = await db.execute(
            select(Vehicle.name_model).where(Vehicle.id == log.vehicle_id)
        )
        vehicle_name = v_result.scalar_one_or_none()
        responses.append(
            FuelLogResponse(
                id=log.id,
                vehicle_id=log.vehicle_id,
                trip_id=log.trip_id,
                liters=log.liters,
                cost=log.cost,
                log_date=log.log_date,
                created_at=log.created_at,
                vehicle_name=vehicle_name,
            )
        )

    return FuelLogListResponse(fuel_logs=responses, total=len(responses))


@router.post("/fuel-logs", response_model=FuelLogResponse, status_code=status.HTTP_201_CREATED)
async def create_fuel_log(
    body: FuelLogCreate,
    current_user: User = Depends(require_permission("FuelExpenses", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Manual fuel log — for fuel logged outside a trip-completion flow."""
    # Verify vehicle exists
    v_result = await db.execute(select(Vehicle).where(Vehicle.id == body.vehicle_id))
    vehicle = v_result.scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    log = FuelLog(**body.model_dump())
    db.add(log)
    await db.commit()
    await db.refresh(log)

    return FuelLogResponse(
        id=log.id,
        vehicle_id=log.vehicle_id,
        trip_id=log.trip_id,
        liters=log.liters,
        cost=log.cost,
        log_date=log.log_date,
        created_at=log.created_at,
        vehicle_name=vehicle.name_model,
    )


# ─── Expenses ──────────────────────────────────────────

@router.get("/expenses", response_model=ExpenseListResponse)
async def list_expenses(
    vehicle_id: int | None = None,
    trip_id: int | None = None,
    type_filter: str | None = Query(None, alias="type"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List Toll/Other expenses."""
    query = select(Expense)

    if vehicle_id:
        query = query.where(Expense.vehicle_id == vehicle_id)
    if trip_id:
        query = query.where(Expense.trip_id == trip_id)
    if type_filter:
        query = query.where(Expense.type == type_filter)

    query = query.order_by(Expense.id.desc())
    result = await db.execute(query)
    expenses = result.scalars().all()

    responses = []
    for exp in expenses:
        v_result = await db.execute(
            select(Vehicle.name_model).where(Vehicle.id == exp.vehicle_id)
        )
        vehicle_name = v_result.scalar_one_or_none()
        responses.append(
            ExpenseResponse(
                id=exp.id,
                trip_id=exp.trip_id,
                vehicle_id=exp.vehicle_id,
                type=exp.type,
                amount=exp.amount,
                expense_date=exp.expense_date,
                description=exp.description,
                created_at=exp.created_at,
                vehicle_name=vehicle_name,
            )
        )

    return ExpenseListResponse(expenses=responses, total=len(responses))


@router.post("/expenses", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
async def create_expense(
    body: ExpenseCreate,
    current_user: User = Depends(require_permission("FuelExpenses", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Add an expense entry — Toll or Other."""
    if body.type not in ("Toll", "Other"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expense type must be 'Toll' or 'Other'.",
        )

    # Verify vehicle exists
    v_result = await db.execute(select(Vehicle).where(Vehicle.id == body.vehicle_id))
    vehicle = v_result.scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    expense = Expense(**body.model_dump())
    db.add(expense)
    await db.commit()
    await db.refresh(expense)

    return ExpenseResponse(
        id=expense.id,
        trip_id=expense.trip_id,
        vehicle_id=expense.vehicle_id,
        type=expense.type,
        amount=expense.amount,
        expense_date=expense.expense_date,
        description=expense.description,
        created_at=expense.created_at,
        vehicle_name=vehicle.name_model,
    )
