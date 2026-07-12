"""ORM model for the `settings` table (single-row config)."""
from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.sql import func

from app.core.database import Base


class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    depot_name = Column(String(150), nullable=False, default="Main Depot")
    currency = Column(String(10), nullable=False, default="INR")
    distance_unit = Column(String(10), nullable=False, default="km")
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
