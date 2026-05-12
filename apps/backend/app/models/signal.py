"""VehicleSignal — TimescaleDB hypertable.

The migration partitions this table by `time` (weekly chunks).
The covering index on (vin, path, time DESC) serves all time-range queries.
"""

from datetime import datetime

from sqlalchemy import Boolean, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class VehicleSignal(Base):
    __tablename__ = "vehicle_signals"

    # TimescaleDB requires the partition key to be part of the PK
    time: Mapped[datetime] = mapped_column(primary_key=True, nullable=False)
    vin: Mapped[str] = mapped_column(
        String(17), ForeignKey("vehicles.vin", ondelete="CASCADE"), primary_key=True, nullable=False
    )
    path: Mapped[str] = mapped_column(String(255), primary_key=True, nullable=False)

    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)

    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="normal", nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    __table_args__ = (
        Index("ix_vehicle_signals_vin_path_time", "vin", "path", "time"),
    )
