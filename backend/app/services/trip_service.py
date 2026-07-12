"""
Trip service — dispatch / complete / cancel cascades.

Every cascade runs as a single atomic transaction (RULES.md rule 10).
If any step fails, the entire transaction is rolled back.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.driver import Driver
from app.models.fuel_log import FuelLog
from app.models.trip import Trip
from app.models.vehicle import Vehicle
from app.services.vehicle_service import compute_current_odometer


async def dispatch_trip(db: AsyncSession, trip_id: int) -> Trip:
    """
    CONTEXT.md §7.1 — Draft → Dispatched cascade.

    5 preconditions (all must pass before any row is touched):
    1. cargo_weight_kg <= vehicle.max_load_capacity_kg
    2. vehicle.status == 'Available'
    3. driver.status == 'Available'
    4. driver.license_expiry_date is in the future
    5. driver.status != 'Suspended'  (redundant with #3 but explicit per spec)

    On success (atomic):
    1. trip.status = 'Dispatched', trip.dispatched_at = NOW()
    2. trip.start_odometer_km = vehicle's computed odometer
    3. vehicle.status = 'On Trip'
    4. driver.status = 'On Trip'
    """
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")

    if trip.status != "Draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Trip is '{trip.status}', only 'Draft' trips can be dispatched.",
        )

    if trip.vehicle_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot dispatch: no vehicle assigned to this trip.",
        )
    if trip.driver_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot dispatch: no driver assigned to this trip.",
        )

    # Load vehicle and driver
    v_result = await db.execute(select(Vehicle).where(Vehicle.id == trip.vehicle_id))
    vehicle = v_result.scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Assigned vehicle not found."
        )

    d_result = await db.execute(select(Driver).where(Driver.id == trip.driver_id))
    driver = d_result.scalar_one_or_none()
    if driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Assigned driver not found."
        )

    # --- 5 Preconditions (fail fast with specific reason) ---
    errors = []

    # 1. Cargo capacity
    if trip.cargo_weight_kg > vehicle.max_load_capacity_kg:
        errors.append(
            f"Cargo weight ({trip.cargo_weight_kg} kg) exceeds vehicle capacity "
            f"({vehicle.max_load_capacity_kg} kg)."
        )

    # 2. Vehicle must be Available
    if vehicle.status != "Available":
        errors.append(f"Vehicle is '{vehicle.status}', must be 'Available'.")

    # 3. Driver must be Available
    if driver.status != "Available":
        errors.append(f"Driver is '{driver.status}', must be 'Available'.")

    # 4. License not expired
    if driver.license_expiry_date <= date.today():
        errors.append(
            f"Driver's license expired on {driver.license_expiry_date}."
        )

    # 5. Driver not Suspended (explicit per spec, overlaps with #3)
    if driver.status == "Suspended":
        errors.append("Driver is suspended.")

    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dispatch precondition(s) failed: " + " | ".join(errors),
        )

    # --- All clear — atomic cascade ---
    current_odometer = await compute_current_odometer(db, vehicle.id)

    trip.status = "Dispatched"
    trip.dispatched_at = datetime.utcnow()
    trip.start_odometer_km = current_odometer
    vehicle.status = "On Trip"
    driver.status = "On Trip"

    await db.commit()
    await db.refresh(trip)
    return trip


async def complete_trip(
    db: AsyncSession,
    trip_id: int,
    final_odometer_km: Decimal,
    fuel_consumed_liters: Decimal,
    fuel_cost: Decimal,
) -> Trip:
    """
    CONTEXT.md §7.2 — Dispatched → Completed cascade.

    Atomic:
    1. Set trip.final_odometer_km (distance_km auto-derives in DB)
    2. Set trip.fuel_consumed_liters
    3. Compute revenue = vehicle.rate_per_km * distance_km, store once
    4. Insert fuel_log row
    5. trip.status = 'Completed', trip.completed_at = NOW()
    6. vehicle.status = 'Available'
    7. driver.status = 'Available'
    """
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")

    if trip.status != "Dispatched":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Trip is '{trip.status}', only 'Dispatched' trips can be completed.",
        )

    if trip.vehicle_id is None or trip.driver_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trip has no vehicle/driver assigned — cannot complete.",
        )

    # Validate final_odometer > start_odometer
    if trip.start_odometer_km is not None and final_odometer_km <= trip.start_odometer_km:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"final_odometer_km ({final_odometer_km}) must be greater than "
            f"start_odometer_km ({trip.start_odometer_km}).",
        )

    # Load vehicle and driver
    v_result = await db.execute(select(Vehicle).where(Vehicle.id == trip.vehicle_id))
    vehicle = v_result.scalar_one_or_none()
    d_result = await db.execute(select(Driver).where(Driver.id == trip.driver_id))
    driver = d_result.scalar_one_or_none()

    if vehicle is None or driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle or driver not found.",
        )

    # --- Atomic cascade ---
    trip.final_odometer_km = final_odometer_km
    trip.fuel_consumed_liters = fuel_consumed_liters

    # Compute distance manually to calculate revenue
    # (the DB generated column will compute automatically, but we need the value now)
    distance = final_odometer_km - (trip.start_odometer_km or Decimal("0"))
    trip.revenue = vehicle.rate_per_km * distance

    # Insert fuel_log row (CONTEXT.md §7.2 step 4)
    fuel_log = FuelLog(
        vehicle_id=trip.vehicle_id,
        trip_id=trip.id,
        liters=fuel_consumed_liters,
        cost=fuel_cost,
        log_date=date.today(),
    )
    db.add(fuel_log)

    trip.status = "Completed"
    trip.completed_at = datetime.utcnow()
    vehicle.status = "Available"
    driver.status = "Available"

    await db.commit()
    await db.refresh(trip)
    return trip


async def cancel_trip(db: AsyncSession, trip_id: int) -> Trip:
    """
    CONTEXT.md §7.3 — Draft or Dispatched → Cancelled cascade.

    If Dispatched: restore vehicle + driver to Available.
    If Draft: no vehicle/driver status change needed.
    Never writes revenue.
    """
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")

    if trip.status not in ("Draft", "Dispatched"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Trip is '{trip.status}', only 'Draft' or 'Dispatched' trips can be cancelled.",
        )

    was_dispatched = trip.status == "Dispatched"

    trip.status = "Cancelled"
    trip.cancelled_at = datetime.utcnow()

    if was_dispatched:
        # Restore vehicle and driver
        if trip.vehicle_id:
            v_result = await db.execute(select(Vehicle).where(Vehicle.id == trip.vehicle_id))
            vehicle = v_result.scalar_one_or_none()
            if vehicle:
                vehicle.status = "Available"

        if trip.driver_id:
            d_result = await db.execute(select(Driver).where(Driver.id == trip.driver_id))
            driver = d_result.scalar_one_or_none()
            if driver:
                driver.status = "Available"

    await db.commit()
    await db.refresh(trip)
    return trip
