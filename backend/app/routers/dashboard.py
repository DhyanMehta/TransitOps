"""
Dashboard router for real-time KPIs and fleet status.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import require_permission, AccessLevel
from app.dependencies import get_current_user
from app.schemas.dashboard import KPIResponse, VehicleStatusSummary
from app.services import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/kpis", response_model=KPIResponse)
async def get_kpis(
    vehicle_type: str | None = None,
    status: str | None = None,
    region: str | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """
    Returns high-level KPIs, optionally filtering vehicle metrics.
    """
    return await dashboard_service.get_kpis(
        db=db,
        vehicle_type=vehicle_type,
        status=status,
        region=region,
    )


@router.get("/vehicle-status-summary", response_model=VehicleStatusSummary)
async def get_vehicle_status_summary(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """
    Returns counts of vehicles by their current status.
    """
    return await dashboard_service.get_vehicle_status_summary(db=db)
