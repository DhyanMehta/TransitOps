"""
Maintenance router — list + create + close.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import AccessLevel, require_permission
from app.dependencies import get_current_user
from app.models.maintenance_log import MaintenanceLog
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.maintenance import (
    MaintenanceCreate,
    MaintenanceListResponse,
    MaintenanceResponse,
)
from app.services.maintenance_service import close_maintenance, create_maintenance

router = APIRouter(prefix="/api/maintenance", tags=["Maintenance"])


async def _maint_to_response(db: AsyncSession, log: MaintenanceLog) -> MaintenanceResponse:
    """Enriches with vehicle name."""
    vehicle_name = None
    if log.vehicle_id:
        v_result = await db.execute(
            select(Vehicle.name_model).where(Vehicle.id == log.vehicle_id)
        )
        vehicle_name = v_result.scalar_one_or_none()

    return MaintenanceResponse(
        id=log.id,
        vehicle_id=log.vehicle_id,
        service_type=log.service_type,
        description=log.description,
        cost=log.cost,
        status=log.status,
        service_date=log.service_date,
        closed_at=log.closed_at,
        created_at=log.created_at,
        vehicle_name=vehicle_name,
    )


@router.get("", response_model=MaintenanceListResponse)
async def list_maintenance(
    vehicle_id: int | None = None,
    status_filter: str | None = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List service records."""
    query = select(MaintenanceLog)

    if vehicle_id:
        query = query.where(MaintenanceLog.vehicle_id == vehicle_id)
    if status_filter:
        query = query.where(MaintenanceLog.status == status_filter)

    query = query.order_by(MaintenanceLog.id.desc())
    result = await db.execute(query)
    logs = result.scalars().all()

    responses = [await _maint_to_response(db, log) for log in logs]
    return MaintenanceListResponse(records=responses, total=len(responses))


@router.post("", response_model=MaintenanceResponse, status_code=status.HTTP_201_CREATED)
async def create_maintenance_endpoint(
    body: MaintenanceCreate,
    current_user: User = Depends(require_permission("Maintenance", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Creates a maintenance record. Cascades vehicle to In Shop."""
    log = await create_maintenance(
        db,
        vehicle_id=body.vehicle_id,
        service_type=body.service_type,
        description=body.description,
        cost=float(body.cost),
        service_date=body.service_date,
    )
    return await _maint_to_response(db, log)


@router.patch("/{maintenance_id}/close", response_model=MaintenanceResponse)
async def close_maintenance_endpoint(
    maintenance_id: int,
    current_user: User = Depends(require_permission("Maintenance", AccessLevel.EDIT)),
    db: AsyncSession = Depends(get_db),
):
    """Closes a maintenance record. Restores vehicle to Available (unless Retired)."""
    log = await close_maintenance(db, maintenance_id)
    return await _maint_to_response(db, log)
