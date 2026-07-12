"""
Dashboard service — computes KPIs and vehicle status summaries.
"""
from __future__ import annotations

from fastapi import Query
from sqlalchemy import func, select, literal_column
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trip import Trip
from app.models.vehicle import Vehicle
from app.models.driver import Driver
from app.schemas.dashboard import KPIResponse, VehicleStatusCount, VehicleStatusSummary


async def get_kpis(
    db: AsyncSession,
    vehicle_type: str | None = None,
    status: str | None = None,
    region: str | None = None,
) -> KPIResponse:
    """
    Computes real-time KPI metrics.
    Filters (vehicle_type, status, region) apply to vehicle counts.
    """
    # 1. Base vehicle queries (filtered)
    v_query = select(Vehicle)
    if vehicle_type:
        v_query = v_query.where(Vehicle.type == vehicle_type)
    if status:
        v_query = v_query.where(Vehicle.status == status)
    if region:
        v_query = v_query.where(Vehicle.region == region)

    v_result = await db.execute(v_query)
    vehicles = v_result.scalars().all()

    active_vehicles = sum(1 for v in vehicles if v.status != "Retired")
    available_vehicles = sum(1 for v in vehicles if v.status == "Available")
    in_maintenance_vehicles = sum(1 for v in vehicles if v.status == "In Shop")
    on_trip_vehicles = sum(1 for v in vehicles if v.status == "On Trip")
    retired_vehicles = sum(1 for v in vehicles if v.status == "Retired")

    fleet_utilization_pct = 0.0
    if active_vehicles > 0:
        fleet_utilization_pct = (on_trip_vehicles / active_vehicles) * 100.0

    # 2. Trip queries (unfiltered by vehicle params, unless required)
    # The prompt says: "All filters apply to the vehicle-based counts"
    # So trips are global counts.
    active_trips_query = select(func.count(Trip.id)).where(Trip.status == "Dispatched")
    pending_trips_query = select(func.count(Trip.id)).where(Trip.status == "Draft")
    
    # 3. Driver queries (global counts)
    drivers_on_duty_query = select(func.count(Driver.id)).where(Driver.status == "On Trip")

    active_trips = (await db.execute(active_trips_query)).scalar_one_or_none() or 0
    pending_trips = (await db.execute(pending_trips_query)).scalar_one_or_none() or 0
    drivers_on_duty = (await db.execute(drivers_on_duty_query)).scalar_one_or_none() or 0

    return KPIResponse(
        active_vehicles=active_vehicles,
        available_vehicles=available_vehicles,
        in_maintenance_vehicles=in_maintenance_vehicles,
        on_trip_vehicles=on_trip_vehicles,
        retired_vehicles=retired_vehicles,
        active_trips=active_trips,
        pending_trips=pending_trips,
        drivers_on_duty=drivers_on_duty,
        fleet_utilization_pct=fleet_utilization_pct,
    )


async def get_vehicle_status_summary(db: AsyncSession) -> VehicleStatusSummary:
    """
    Returns global vehicle status counts.
    """
    result = await db.execute(
        select(Vehicle.status, func.count(Vehicle.id))
        .group_by(Vehicle.status)
    )
    rows = result.all()
    
    # Ensure all possible statuses are represented even if 0
    counts = {row[0]: row[1] for row in rows}
    
    statuses = [
        VehicleStatusCount(status="Available", count=counts.get("Available", 0)),
        VehicleStatusCount(status="On Trip", count=counts.get("On Trip", 0)),
        VehicleStatusCount(status="In Shop", count=counts.get("In Shop", 0)),
        VehicleStatusCount(status="Retired", count=counts.get("Retired", 0)),
    ]
    return VehicleStatusSummary(statuses=statuses)
