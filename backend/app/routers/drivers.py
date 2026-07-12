"""
Drivers router — CRUD + suspend/reinstate.
Status never set via generic PUT — only through specific action endpoints.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import AccessLevel, require_permission
from app.dependencies import get_current_user
from app.models.driver import Driver
from app.models.trip import Trip
from app.models.user import User
from app.schemas.driver import (
    DriverCreate,
    DriverListResponse,
    DriverResponse,
    DriverUpdate,
)
from app.services.driver_service import reinstate_driver, suspend_driver

router = APIRouter(prefix="/api/drivers", tags=["Drivers"])


async def _driver_to_response(db: AsyncSession, driver: Driver) -> DriverResponse:
    """Enriches a Driver with live-computed trip completion stats."""
    # Total trips assigned to this driver
    total_result = await db.execute(
        select(func.count()).where(Trip.driver_id == driver.id).select_from(Trip)
    )
    total_trips = total_result.scalar_one() or 0

    # Completed trips
    completed_result = await db.execute(
        select(func.count())
        .where(Trip.driver_id == driver.id, Trip.status == "Completed")
        .select_from(Trip)
    )
    completed_trips = completed_result.scalar_one() or 0

    pct = round((completed_trips / total_trips) * 100, 2) if total_trips > 0 else None

    return DriverResponse(
        id=driver.id,
        name=driver.name,
        license_number=driver.license_number,
        license_category=driver.license_category,
        license_expiry_date=driver.license_expiry_date,
        contact_number=driver.contact_number,
        safety_score=driver.safety_score,
        status=driver.status,
        trip_completion_pct=pct,
        total_trips=total_trips,
        completed_trips=completed_trips,
        created_at=driver.created_at,
        updated_at=driver.updated_at,
    )


@router.get("", response_model=DriverListResponse)
async def list_drivers(
    status_filter: str | None = Query(None, alias="status"),
    search: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List + filter. Computes trip completion % live with single subquery."""
    subq = (
        select(
            Trip.driver_id,
            func.count(Trip.id).label("total_trips"),
            func.count(Trip.id).filter(Trip.status == "Completed").label("completed_trips")
        )
        .group_by(Trip.driver_id)
        .subquery()
    )

    query = (
        select(
            Driver,
            func.coalesce(subq.c.total_trips, 0).label("total_trips"),
            func.coalesce(subq.c.completed_trips, 0).label("completed_trips")
        )
        .outerjoin(subq, Driver.id == subq.c.driver_id)
    )

    if status_filter:
        query = query.where(Driver.status == status_filter)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Driver.name.ilike(pattern),
                Driver.license_number.ilike(pattern),
            )
        )

    query = query.order_by(Driver.id)
    result = await db.execute(query)
    rows = result.all()

    responses = []
    for driver, total_trips, completed_trips in rows:
        pct = round((completed_trips / total_trips) * 100, 2) if total_trips > 0 else 0
        responses.append(
            DriverResponse(
                id=driver.id,
                name=driver.name,
                license_number=driver.license_number,
                license_category=driver.license_category,
                license_expiry_date=driver.license_expiry_date,
                contact_number=driver.contact_number,
                safety_score=driver.safety_score,
                status=driver.status,
                trip_completion_pct=pct,
                total_trips=total_trips,
                completed_trips=completed_trips,
                created_at=driver.created_at,
                updated_at=driver.updated_at,
            )
        )

    return DriverListResponse(drivers=responses, total=len(responses))


@router.post("", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
async def create_driver(
    body: DriverCreate,
    current_user: User = Depends(require_permission("Drivers", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Register a driver. Validates license_number uniqueness."""
    existing = await db.execute(
        select(Driver).where(Driver.license_number == body.license_number)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"License number '{body.license_number}' already exists.",
        )

    driver = Driver(**body.model_dump())
    db.add(driver)
    await db.commit()
    await db.refresh(driver)
    return await _driver_to_response(db, driver)


@router.get("/{driver_id}", response_model=DriverResponse)
async def get_driver(
    driver_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Detail + trip history stats."""
    result = await db.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()
    if driver is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")
    return await _driver_to_response(db, driver)


@router.put("/{driver_id}", response_model=DriverResponse)
async def update_driver(
    driver_id: int,
    body: DriverUpdate,
    current_user: User = Depends(require_permission("Drivers", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Edits static fields. No status field accepted."""
    result = await db.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()
    if driver is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")

    # Check license_number uniqueness on change
    update_data = body.model_dump(exclude_unset=True)
    if "license_number" in update_data:
        existing = await db.execute(
            select(Driver).where(
                Driver.license_number == update_data["license_number"],
                Driver.id != driver_id,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"License number '{update_data['license_number']}' already exists.",
            )

    for field, value in update_data.items():
        setattr(driver, field, value)

    await db.commit()
    await db.refresh(driver)
    return await _driver_to_response(db, driver)


@router.patch("/{driver_id}/suspend", response_model=DriverResponse)
async def suspend_driver_endpoint(
    driver_id: int,
    current_user: User = Depends(require_permission("Drivers", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Suspend a driver — Safety Officer action."""
    driver = await suspend_driver(db, driver_id)
    return await _driver_to_response(db, driver)


@router.patch("/{driver_id}/reinstate", response_model=DriverResponse)
async def reinstate_driver_endpoint(
    driver_id: int,
    current_user: User = Depends(require_permission("Drivers", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Reinstate a driver from Suspended or Off Duty."""
    driver = await reinstate_driver(db, driver_id)
    return await _driver_to_response(db, driver)
