"""
Reports service — computes analytics, aggregations, and CSV exports.
"""
from __future__ import annotations

import csv
import io
from decimal import Decimal

from sqlalchemy import func, select, literal_column
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fuel_log import FuelLog
from app.models.maintenance_log import MaintenanceLog
from app.models.trip import Trip
from app.models.vehicle import Vehicle
from app.schemas.report import (
    CostliestVehicle,
    CostliestVehiclesResponse,
    MonthlyRevenueItem,
    MonthlyRevenueResponse,
    ReportSummary,
)


async def get_reports_summary(db: AsyncSession) -> ReportSummary:
    # 1. Fuel Efficiency: AVG(distance_km / fuel_consumed_liters)
    # where fuel_consumed_liters > 0 and status='Completed'
    eff_query = select(
        func.avg(Trip.distance_km / Trip.fuel_consumed_liters)
    ).where(
        Trip.status == "Completed",
        Trip.fuel_consumed_liters > 0
    )
    avg_fuel_eff = (await db.execute(eff_query)).scalar_one_or_none()
    
    # 2. Fleet Utilization
    v_result = await db.execute(select(Vehicle))
    vehicles = v_result.scalars().all()
    active_vehicles = sum(1 for v in vehicles if v.status != "Retired")
    on_trip_vehicles = sum(1 for v in vehicles if v.status == "On Trip")
    
    fleet_utilization_pct = 0.0
    if active_vehicles > 0:
        fleet_utilization_pct = (on_trip_vehicles / active_vehicles) * 100.0

    # 3. Operational Cost
    fuel_cost = (await db.execute(select(func.sum(FuelLog.cost)))).scalar_one_or_none() or Decimal("0")
    maint_cost = (await db.execute(select(func.sum(MaintenanceLog.cost)))).scalar_one_or_none() or Decimal("0")
    total_operational_cost = fuel_cost + maint_cost

    # 4. Vehicle ROI: AVG((Revenue - (Maintenance + Fuel)) / Acquisition Cost)
    # Revenue is in trips. Maintenance is in maintenance_logs. Fuel is in fuel_logs.
    # It's easier to do this in Python since we need it per vehicle.
    roi_list = []
    
    for v in vehicles:
        if v.acquisition_cost <= 0:
            continue
            
        v_rev = (await db.execute(
            select(func.sum(Trip.revenue)).where(Trip.vehicle_id == v.id, Trip.status == "Completed")
        )).scalar_one_or_none() or Decimal("0")
        
        v_fuel = (await db.execute(
            select(func.sum(FuelLog.cost)).where(FuelLog.vehicle_id == v.id)
        )).scalar_one_or_none() or Decimal("0")
        
        v_maint = (await db.execute(
            select(func.sum(MaintenanceLog.cost)).where(MaintenanceLog.vehicle_id == v.id)
        )).scalar_one_or_none() or Decimal("0")
        
        roi = float(v_rev - (v_fuel + v_maint)) / float(v_acquisition_cost_override(v))
        roi_list.append(roi)
        
    avg_vehicle_roi = sum(roi_list) / len(roi_list) if roi_list else None

    return ReportSummary(
        avg_fuel_efficiency=float(avg_fuel_eff) if avg_fuel_eff is not None else None,
        fleet_utilization_pct=fleet_utilization_pct,
        total_operational_cost=total_operational_cost,
        avg_vehicle_roi=avg_vehicle_roi,
    )


def v_acquisition_cost_override(v: Vehicle) -> Decimal:
    return v.acquisition_cost


async def get_monthly_revenue(db: AsyncSession) -> MonthlyRevenueResponse:
    # TO_CHAR is Postgres specific. We can use TO_CHAR(completed_at, 'YYYY-MM')
    query = (
        select(
            func.to_char(Trip.completed_at, 'YYYY-MM').label('month'),
            func.sum(Trip.revenue).label('total_revenue')
        )
        .where(Trip.status == "Completed", Trip.completed_at.is_not(None))
        .group_by('month')
        .order_by('month')
    )
    result = await db.execute(query)
    
    data = []
    for row in result.all():
        data.append(MonthlyRevenueItem(month=row[0], revenue=row[1] or Decimal("0")))
        
    return MonthlyRevenueResponse(data=data)


async def get_top_costliest_vehicles(db: AsyncSession) -> CostliestVehiclesResponse:
    # Get all vehicles, compute their costs
    v_result = await db.execute(select(Vehicle))
    vehicles = v_result.scalars().all()
    
    vehicle_costs = []
    for v in vehicles:
        v_fuel = (await db.execute(
            select(func.sum(FuelLog.cost)).where(FuelLog.vehicle_id == v.id)
        )).scalar_one_or_none() or Decimal("0")
        
        v_maint = (await db.execute(
            select(func.sum(MaintenanceLog.cost)).where(MaintenanceLog.vehicle_id == v.id)
        )).scalar_one_or_none() or Decimal("0")
        
        total = v_fuel + v_maint
        vehicle_costs.append(
            CostliestVehicle(
                vehicle_id=v.id,
                registration_number=v.registration_number,
                name_model=v.name_model,
                fuel_cost=v_fuel,
                maintenance_cost=v_maint,
                total_cost=total
            )
        )
        
    vehicle_costs.sort(key=lambda x: x.total_cost, reverse=True)
    return CostliestVehiclesResponse(vehicles=vehicle_costs)


async def export_trips_csv(db: AsyncSession) -> str:
    """
    Exports all trips to a CSV string.
    """
    query = select(Trip).order_by(Trip.id)
    result = await db.execute(query)
    trips = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write Header
    writer.writerow([
        "id", "trip_code", "vehicle_id", "driver_id", 
        "source", "destination", "cargo_weight_kg",
        "status", "start_odometer_km", "final_odometer_km",
        "distance_km", "fuel_consumed_liters", "revenue",
        "created_at", "dispatched_at", "completed_at", "cancelled_at"
    ])
    
    for t in trips:
        writer.writerow([
            t.id, t.trip_code, t.vehicle_id, t.driver_id,
            t.source, t.destination, t.cargo_weight_kg,
            t.status, t.start_odometer_km, t.final_odometer_km,
            t.distance_km, t.fuel_consumed_liters, t.revenue,
            t.created_at, t.dispatched_at, t.completed_at, t.cancelled_at
        ])
        
    return output.getvalue()
