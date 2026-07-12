"""
ORM models — import all models here so Base.metadata sees them.
"""
from app.models.role import Role
from app.models.user import User
from app.models.role_permission import RolePermission
from app.models.settings import Settings
from app.models.vehicle import Vehicle
from app.models.driver import Driver
from app.models.trip import Trip
from app.models.maintenance_log import MaintenanceLog
from app.models.fuel_log import FuelLog
from app.models.expense import Expense

__all__ = [
    "Role",
    "User",
    "RolePermission",
    "Settings",
    "Vehicle",
    "Driver",
    "Trip",
    "MaintenanceLog",
    "FuelLog",
    "Expense",
]
