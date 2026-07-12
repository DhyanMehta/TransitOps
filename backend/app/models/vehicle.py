"""ORM model for the `vehicles` table."""
from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, Numeric, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    registration_number = Column(String(30), unique=True, nullable=False)
    name_model = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)
    max_load_capacity_kg = Column(Numeric(10, 2), nullable=False)
    initial_odometer_km = Column(Numeric(12, 2), nullable=False, default=0)
    acquisition_cost = Column(Numeric(12, 2), nullable=False)
    rate_per_km = Column(Numeric(10, 2), nullable=False, default=0)
    region = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="Available")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    trips = relationship("Trip", back_populates="vehicle")
    maintenance_logs = relationship("MaintenanceLog", back_populates="vehicle")
    fuel_logs = relationship("FuelLog", back_populates="vehicle")
    expenses = relationship("Expense", back_populates="vehicle")
