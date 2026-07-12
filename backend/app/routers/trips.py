"""
Trips router — the core state machine.
CRUD + dispatch/complete/cancel cascades.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import AccessLevel, require_permission
from app.dependencies import get_current_user
from app.models.driver import Driver
from app.models.trip import Trip
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.trip import (
    TripCompleteRequest,
    TripCreate,
    TripListResponse,
    TripResponse,
    TripUpdate,
)
from app.services.trip_service import cancel_trip, complete_trip, dispatch_trip

router = APIRouter(prefix="/api/trips", tags=["Trips"])


async def _trip_to_response(db: AsyncSession, trip: Trip) -> TripResponse:
    """Enriches a Trip with vehicle/driver names."""
    vehicle_name = None
    driver_name = None

    if trip.vehicle_id:
        v_result = await db.execute(
            select(Vehicle.name_model).where(Vehicle.id == trip.vehicle_id)
        )
        vehicle_name = v_result.scalar_one_or_none()

    if trip.driver_id:
        d_result = await db.execute(
            select(Driver.name).where(Driver.id == trip.driver_id)
        )
        driver_name = d_result.scalar_one_or_none()

    return TripResponse(
        id=trip.id,
        trip_code=trip.trip_code,
        source=trip.source,
        destination=trip.destination,
        vehicle_id=trip.vehicle_id,
        driver_id=trip.driver_id,
        cargo_weight_kg=trip.cargo_weight_kg,
        start_odometer_km=trip.start_odometer_km,
        final_odometer_km=trip.final_odometer_km,
        distance_km=trip.distance_km,
        fuel_consumed_liters=trip.fuel_consumed_liters,
        revenue=trip.revenue,
        status=trip.status,
        dispatched_at=trip.dispatched_at,
        completed_at=trip.completed_at,
        cancelled_at=trip.cancelled_at,
        created_by=trip.created_by,
        created_at=trip.created_at,
        updated_at=trip.updated_at,
        vehicle_name=vehicle_name,
        driver_name=driver_name,
    )


@router.get("", response_model=TripListResponse)
async def list_trips(
    status_filter: str | None = Query(None, alias="status"),
    vehicle_id: int | None = None,
    driver_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List + filter trips."""
    query = select(Trip)

    if status_filter:
        query = query.where(Trip.status == status_filter)
    if vehicle_id:
        query = query.where(Trip.vehicle_id == vehicle_id)
    if driver_id:
        query = query.where(Trip.driver_id == driver_id)

    query = query.order_by(Trip.id.desc())
    result = await db.execute(query)
    trips = result.scalars().all()

    responses = [await _trip_to_response(db, t) for t in trips]
    return TripListResponse(trips=responses, total=len(responses))


@router.post("", response_model=TripResponse, status_code=status.HTTP_201_CREATED)
async def create_trip(
    body: TripCreate,
    current_user: User = Depends(require_permission("Trips", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Creates a Draft trip. vehicle_id/driver_id optional at this stage."""
    # Auto-generate trip_code
    result = await db.execute(select(func.count(Trip.id)))
    count = result.scalar() or 0
    generated_code = f"TR{count + 1:03d}"
    
    # Safety check if rows were deleted causing count to lag max_id
    existing = await db.execute(select(Trip).where(Trip.trip_code == generated_code))
    if existing.scalar_one_or_none():
        result_max = await db.execute(select(func.max(Trip.id)))
        max_id = result_max.scalar() or 0
        generated_code = f"TR{max_id + 1:03d}"

    trip = Trip(**body.model_dump(), trip_code=generated_code, created_by=current_user.id)
    db.add(trip)
    await db.commit()
    await db.refresh(trip)
    return await _trip_to_response(db, trip)


@router.get("/{trip_id}", response_model=TripResponse)
async def get_trip(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Full detail."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")
    return await _trip_to_response(db, trip)


@router.put("/{trip_id}", response_model=TripResponse)
async def update_trip(
    trip_id: int,
    body: TripUpdate,
    current_user: User = Depends(require_permission("Trips", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Edit a Draft trip only. Rejected once Dispatched or later."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")

    if trip.status != "Draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot edit a trip with status '{trip.status}'. Only 'Draft' trips can be edited.",
        )

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(trip, field, value)

    await db.commit()
    await db.refresh(trip)
    return await _trip_to_response(db, trip)


@router.post("/{trip_id}/dispatch", response_model=TripResponse)
async def dispatch_trip_endpoint(
    trip_id: int,
    current_user: User = Depends(require_permission("Trips", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Dispatch cascade — 5 preconditions, atomic transaction."""
    trip = await dispatch_trip(db, trip_id)
    return await _trip_to_response(db, trip)


@router.post("/{trip_id}/complete", response_model=TripResponse)
async def complete_trip_endpoint(
    trip_id: int,
    body: TripCompleteRequest,
    current_user: User = Depends(require_permission("Trips", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Completion cascade — revenue calc, fuel log insert, atomic."""
    trip = await complete_trip(
        db,
        trip_id,
        final_odometer_km=body.final_odometer_km,
        fuel_consumed_liters=body.fuel_consumed_liters,
        fuel_cost=body.fuel_cost,
    )
    return await _trip_to_response(db, trip)


@router.post("/{trip_id}/cancel", response_model=TripResponse)
async def cancel_trip_endpoint(
    trip_id: int,
    current_user: User = Depends(require_permission("Trips", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Cancel cascade — restores vehicle/driver if was Dispatched."""
    trip = await cancel_trip(db, trip_id)
    return await _trip_to_response(db, trip)
