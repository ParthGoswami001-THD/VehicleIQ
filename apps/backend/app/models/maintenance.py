import uuid

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKey


class MaintenanceRecord(Base, UUIDPrimaryKey, TimestampMixin):
    __tablename__ = "maintenance_records"

    vin: Mapped[str] = mapped_column(
        String(17), ForeignKey("vehicles.vin", ondelete="CASCADE"), nullable=False, index=True
    )
    component: Mapped[str] = mapped_column(String(100), nullable=False)
    rul_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    urgency: Mapped[str] = mapped_column(String(20), default="low", nullable=False)
    basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    health_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance_records")  # type: ignore[name-defined]
