"""
Vehicle service — computed odometer + retire logic.

All ORM queries live here (not in routers). Routers call these functions.
"""
from __future__ import annotations

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trip import Trip
from app.models.vehicle import Vehicle


async def compute_current_odometer(db: AsyncSession, vehicle_id: int) -> Decimal:
    """
    Current odometer = MAX(trips.final_odometer_km WHERE status='Completed' AND vehicle_id=X),
    falling back to vehicles.initial_odometer_km if no completed trips exist.
    Never stored — always computed at read time.
    """
    result = await db.execute(
        select(func.max(Trip.final_odometer_km)).where(
            Trip.vehicle_id == vehicle_id,
            Trip.status == "Completed",
        )
    )
    max_odometer = result.scalar_one_or_none()

    if max_odometer is not None:
        return Decimal(str(max_odometer))

    # Fallback to initial odometer
    result = await db.execute(
        select(Vehicle.initial_odometer_km).where(Vehicle.id == vehicle_id)
    )
    initial = result.scalar_one_or_none()
    return Decimal(str(initial)) if initial is not None else Decimal("0")


async def retire_vehicle(db: AsyncSession, vehicle_id: int) -> Vehicle:
    """
    One-way transition to Retired.
    Guard: reject if vehicle is currently On Trip.
    """
    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    vehicle = result.scalar_one_or_none()

    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    if vehicle.status == "On Trip":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot retire a vehicle that is currently On Trip.",
        )

    if vehicle.status == "Retired":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vehicle is already retired.",
        )

    vehicle.status = "Retired"
    await db.commit()
    await db.refresh(vehicle)
    return vehicle
