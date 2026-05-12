from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator


class VssSignal(BaseModel):
    path: Annotated[str, Field(min_length=5, max_length=255, pattern=r"^Vehicle\..+")]
    value: float
    unit: str | None = None
    timestamp: datetime | None = None


class TelemetryIngest(BaseModel):
    vin: Annotated[str, Field(min_length=11, max_length=17)]
    signals: Annotated[list[VssSignal], Field(min_length=1, max_length=200)]

    @field_validator("vin")
    @classmethod
    def normalise_vin(cls, v: str) -> str:
        return v.upper().strip()


class TelemetryResponse(BaseModel):
    vin: str
    signals_accepted: int
    health_score: float
    anomaly_detected: bool
    task_id: str | None = None
