"""ORM model for the `trips` table."""
from __future__ import annotations

from sqlalchemy import Column, Computed, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_code = Column(String(20), unique=True, nullable=False)
    source = Column(String(150), nullable=False)
    destination = Column(String(150), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    cargo_weight_kg = Column(Numeric(10, 2), nullable=False)
    start_odometer_km = Column(Numeric(12, 2), nullable=True)
    final_odometer_km = Column(Numeric(12, 2), nullable=True)
    # distance_km is a DB generated column — never write to it
    distance_km = Column(Numeric(10, 2), Computed("final_odometer_km - start_odometer_km"), nullable=True)
    fuel_consumed_liters = Column(Numeric(10, 2), nullable=True)
    revenue = Column(Numeric(12, 2), nullable=True)
    status = Column(String(20), nullable=False, default="Draft")
    dispatched_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    vehicle = relationship("Vehicle", back_populates="trips")
    driver = relationship("Driver", back_populates="trips")
    fuel_logs = relationship("FuelLog", back_populates="trip")
    expenses = relationship("Expense", back_populates="trip")
