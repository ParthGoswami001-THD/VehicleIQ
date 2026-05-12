import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Vehicle(Base, TimestampMixin):
    __tablename__ = "vehicles"

    # VIN is the natural primary key for vehicles
    vin: Mapped[str] = mapped_column(String(17), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    oem: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    health_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo: Mapped[bool] = mapped_column(default=False, nullable=False)

    # Digital twin state — JSON blob of component health scores
    twin_state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    tenant: Mapped["Tenant"] = relationship(back_populates="vehicles")  # type: ignore[name-defined]
    anomalies: Mapped[list["Anomaly"]] = relationship(  # type: ignore[name-defined]
        back_populates="vehicle", order_by="Anomaly.created_at.desc()"
    )
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship(  # type: ignore[name-defined]
        back_populates="vehicle"
    )
