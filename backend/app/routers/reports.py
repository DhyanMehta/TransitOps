"""
Reports router for analytics and exports.
"""
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import require_permission, AccessLevel
from app.dependencies import get_current_user
from app.schemas.report import (
    CostliestVehiclesResponse,
    MonthlyRevenueResponse,
    ReportSummary,
)
from app.services import reports_service

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/summary", response_model=ReportSummary)
async def get_summary(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """
    Returns the high-level operational KPIs.
    """
    return await reports_service.get_reports_summary(db=db)


@router.get("/monthly-revenue", response_model=MonthlyRevenueResponse)
async def get_monthly_revenue(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """
    Returns aggregated revenue by month for completed trips.
    """
    return await reports_service.get_monthly_revenue(db=db)


@router.get("/top-costliest-vehicles", response_model=CostliestVehiclesResponse)
async def get_top_costliest_vehicles(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """
    Ranks vehicles by total operational cost (fuel + maintenance).
    """
    return await reports_service.get_top_costliest_vehicles(db=db)


@router.get("/export")
async def export_reports(
    format: str = "csv",
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """
    Exports reports data. 
    Supported formats: csv
    """
    if format.lower() == "csv":
        csv_data = await reports_service.export_trips_csv(db=db)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="trips_export.csv"'}
        )
    return Response(content="Format not supported", status_code=400)
