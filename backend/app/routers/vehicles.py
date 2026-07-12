"""
Vehicles router — CRUD + retire.
Status never set via generic PUT — only through cascade endpoints.
"""
from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import AccessLevel, require_permission
from app.dependencies import get_current_user
from app.models.trip import Trip
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.fuel_log import FuelLog
from app.models.maintenance_log import MaintenanceLog
from app.schemas.vehicle import (
    VehicleCreate,
    VehicleListResponse,
    VehicleResponse,
    VehicleUpdate,
    VehicleReportResponse,
)
from app.services.vehicle_service import compute_current_odometer, retire_vehicle

router = APIRouter(prefix="/api/vehicles", tags=["Vehicles"])


async def _vehicle_to_response(db: AsyncSession, vehicle: Vehicle) -> VehicleResponse:
    """Enriches a Vehicle ORM object with the computed odometer."""
    current_odo = await compute_current_odometer(db, vehicle.id)
    return VehicleResponse(
        id=vehicle.id,
        registration_number=vehicle.registration_number,
        name_model=vehicle.name_model,
        type=vehicle.type,
        max_load_capacity_kg=vehicle.max_load_capacity_kg,
        initial_odometer_km=vehicle.initial_odometer_km,
        current_odometer_km=current_odo,
        acquisition_cost=vehicle.acquisition_cost,
        rate_per_km=vehicle.rate_per_km,
        region=vehicle.region,
        status=vehicle.status,
        created_at=vehicle.created_at,
        updated_at=vehicle.updated_at,
    )


@router.get("", response_model=VehicleListResponse)
async def list_vehicles(
    status_filter: str | None = Query(None, alias="status"),
    type_filter: str | None = Query(None, alias="type"),
    region: str | None = None,
    search: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List + filter vehicles. Computes current odometer live with single subquery."""
    subq = (
        select(Trip.vehicle_id, func.max(Trip.final_odometer_km).label("max_odo"))
        .where(Trip.status == "Completed")
        .group_by(Trip.vehicle_id)
        .subquery()
    )

    query = (
        select(Vehicle, func.coalesce(subq.c.max_odo, Vehicle.initial_odometer_km).label("current_odometer_km"))
        .outerjoin(subq, Vehicle.id == subq.c.vehicle_id)
    )

    if status_filter:
        query = query.where(Vehicle.status == status_filter)
    if type_filter:
        query = query.where(Vehicle.type == type_filter)
    if region:
        query = query.where(Vehicle.region == region)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Vehicle.registration_number.ilike(pattern),
                Vehicle.name_model.ilike(pattern),
            )
        )

    query = query.order_by(Vehicle.id)
    result = await db.execute(query)
    rows = result.all()

    responses = []
    for vehicle, current_odo in rows:
        responses.append(
            VehicleResponse(
                id=vehicle.id,
                registration_number=vehicle.registration_number,
                name_model=vehicle.name_model,
                type=vehicle.type,
                max_load_capacity_kg=vehicle.max_load_capacity_kg,
                initial_odometer_km=vehicle.initial_odometer_km,
                current_odometer_km=current_odo,
                acquisition_cost=vehicle.acquisition_cost,
                rate_per_km=vehicle.rate_per_km,
                region=vehicle.region,
                status=vehicle.status,
                created_at=vehicle.created_at,
                updated_at=vehicle.updated_at,
            )
        )

    return VehicleListResponse(vehicles=responses, total=len(responses))


@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
async def create_vehicle(
    body: VehicleCreate,
    current_user: User = Depends(require_permission("Fleet", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Register a vehicle. Validates uniqueness + acquisition_cost > 0."""
    # Check registration_number uniqueness (friendly error, not raw DB error)
    existing = await db.execute(
        select(Vehicle).where(Vehicle.registration_number == body.registration_number)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Registration number '{body.registration_number}' already exists.",
        )

    vehicle = Vehicle(**body.model_dump())
    db.add(vehicle)
    await db.commit()
    await db.refresh(vehicle)
    return await _vehicle_to_response(db, vehicle)


@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Detail + computed odometer."""
    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    vehicle = result.scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")
    return await _vehicle_to_response(db, vehicle)


@router.put("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: int,
    body: VehicleUpdate,
    current_user: User = Depends(require_permission("Fleet", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Edits static fields only — never accepts status."""
    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    vehicle = result.scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(vehicle, field, value)

    await db.commit()
    await db.refresh(vehicle)
    return await _vehicle_to_response(db, vehicle)


@router.patch("/{vehicle_id}/retire", response_model=VehicleResponse)
async def retire_vehicle_endpoint(
    vehicle_id: int,
    current_user: User = Depends(require_permission("Fleet", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """One-way transition to Retired. Rejects if On Trip."""
    vehicle = await retire_vehicle(db, vehicle_id)
    return await _vehicle_to_response(db, vehicle)


@router.get("/{vehicle_id}/report", response_model=VehicleReportResponse)
async def get_vehicle_report(
    vehicle_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns per-vehicle operational cost, ROI, and fuel efficiency."""
    # Check if vehicle exists
    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    vehicle = result.scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    v_fuel = (await db.execute(
        select(func.sum(FuelLog.cost)).where(FuelLog.vehicle_id == vehicle_id)
    )).scalar_one_or_none() or Decimal("0")
    
    v_maint = (await db.execute(
        select(func.sum(MaintenanceLog.cost)).where(MaintenanceLog.vehicle_id == vehicle_id)
    )).scalar_one_or_none() or Decimal("0")
    
    operational_cost = float(v_fuel + v_maint)

    v_rev = (await db.execute(
        select(func.sum(Trip.revenue)).where(Trip.vehicle_id == vehicle_id, Trip.status == "Completed")
    )).scalar_one_or_none() or Decimal("0")

    acq_cost = float(vehicle.acquisition_cost) if vehicle.acquisition_cost else 0.0
    roi = 0.0
    if acq_cost > 0:
        roi = (float(v_rev) - operational_cost) / acq_cost * 100.0

    t_data = await db.execute(
        select(
            func.sum(Trip.distance_km).label("tot_dist"),
            func.sum(Trip.fuel_consumed_liters).label("tot_fuel")
        ).where(Trip.vehicle_id == vehicle_id, Trip.status == "Completed")
    )
    t_row = t_data.fetchone()
    tot_dist = float(t_row[0] or 0.0)
    tot_fuel = float(t_row[1] or 0.0)
    
    fuel_efficiency = 0.0
    if tot_fuel > 0:
        fuel_efficiency = tot_dist / tot_fuel

    return VehicleReportResponse(
        vehicle_id=vehicle_id,
        operational_cost=operational_cost,
        roi=roi,
        fuel_efficiency=fuel_efficiency
    )
