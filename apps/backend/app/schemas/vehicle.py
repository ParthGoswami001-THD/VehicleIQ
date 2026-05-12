from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class TwinComponentSchema(BaseModel):
    name: str
    health_score: float
    status: str  # healthy | advisory | warning | critical
    primary_signals: list[str]


class VehicleSchema(BaseModel):
    vin: str
    oem: str | None
    model: str | None
    year: int | None
    health_score: float
    last_seen: datetime | None
    twin_state: dict | None
    open_anomaly_count: int = 0
    is_demo: bool

    model_config = {"from_attributes": True}


class FleetVehicleSummary(BaseModel):
    vin: str
    oem: str | None
    model: str | None
    health_score: float
    last_seen: datetime | None
    open_anomaly_count: int
    severity_max: str | None  # worst open anomaly severity

    model_config = {"from_attributes": True}


class SignalHistoryPoint(BaseModel):
    time: datetime
    value: float
    is_anomaly: bool
    severity: str


class SignalHistoryResponse(BaseModel):
    vin: str
    path: str
    range: str
    points: list[SignalHistoryPoint]
