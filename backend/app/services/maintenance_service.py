"""
Maintenance service — create / close cascades.

Each cascade is a single atomic transaction (RULES.md rule 10).
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.maintenance_log import MaintenanceLog
from app.models.vehicle import Vehicle


async def create_maintenance(
    db: AsyncSession,
    vehicle_id: int,
    service_type: str,
    description: str | None = None,
    cost: float = 0,
    service_date: date | None = None,
) -> MaintenanceLog:
    """
    CONTEXT.md §7.4 — vehicle → In Shop cascade.

    Atomic:
    1. Insert maintenance_log with status='In Shop'
    2. Set vehicle.status = 'In Shop'

    Guards: reject if vehicle is Retired.
    """
    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    vehicle = result.scalar_one_or_none()

    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    if vehicle.status == "Retired":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot create maintenance for a retired vehicle.",
        )

    if vehicle.status == "On Trip":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot create maintenance for a vehicle currently On Trip.",
        )

    log = MaintenanceLog(
        vehicle_id=vehicle_id,
        service_type=service_type,
        description=description,
        cost=cost,
        service_date=service_date or date.today(),
    )
    db.add(log)
    vehicle.status = "In Shop"

    await db.commit()
    await db.refresh(log)
    return log


async def close_maintenance(db: AsyncSession, maintenance_id: int) -> MaintenanceLog:
    """
    CONTEXT.md §7.5 — In Shop → Completed cascade.

    Atomic:
    1. Set maintenance_logs.status = 'Completed', closed_at = NOW()
    2. Set vehicles.status = 'Available'
       UNLESS the vehicle was Retired before maintenance started — leave it Retired.
       (Default: a Retired vehicle cannot enter maintenance, so this is an edge-case guard.)
    """
    result = await db.execute(
        select(MaintenanceLog).where(MaintenanceLog.id == maintenance_id)
    )
    log = result.scalar_one_or_none()

    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Maintenance record not found."
        )

    if log.status != "In Shop":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Maintenance is '{log.status}', only 'In Shop' records can be closed.",
        )

    log.status = "Completed"
    log.closed_at = datetime.utcnow()

    # Restore vehicle unless it's Retired
    v_result = await db.execute(select(Vehicle).where(Vehicle.id == log.vehicle_id))
    vehicle = v_result.scalar_one_or_none()
    if vehicle and vehicle.status != "Retired":
        vehicle.status = "Available"

    await db.commit()
    await db.refresh(log)
    return log
