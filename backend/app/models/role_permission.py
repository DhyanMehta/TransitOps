"""ORM model for the `role_permissions` table."""
from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base


class RolePermission(Base):
    __tablename__ = "role_permissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    module = Column(String(50), nullable=False)
    access_level = Column(String(10), nullable=False, default="None")

    __table_args__ = (UniqueConstraint("role_id", "module"),)

    # Relationships
    role = relationship("Role", back_populates="permissions")
