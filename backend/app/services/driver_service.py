"""
Driver service — suspend / reinstate logic.
"""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.driver import Driver


async def suspend_driver(db: AsyncSession, driver_id: int) -> Driver:
    """Sets driver status to Suspended."""
    result = await db.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()

    if driver is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")

    if driver.status == "On Trip":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot suspend a driver who is currently On Trip.",
        )

    if driver.status == "Suspended":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Driver is already suspended.",
        )

    driver.status = "Suspended"
    await db.commit()
    await db.refresh(driver)
    return driver


async def reinstate_driver(db: AsyncSession, driver_id: int) -> Driver:
    """Sets driver status back to Available from Suspended or Off Duty."""
    result = await db.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()

    if driver is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found.")

    if driver.status not in ("Suspended", "Off Duty"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reinstate a driver with status '{driver.status}'. "
            f"Only 'Suspended' or 'Off Duty' drivers can be reinstated.",
        )

    driver.status = "Available"
    await db.commit()
    await db.refresh(driver)
    return driver
