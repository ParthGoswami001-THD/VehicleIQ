from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class AnomalySchema(BaseModel):
    id: uuid.UUID
    vin: str
    path: str
    severity: str
    fault_type: str
    value: float | None
    threshold: float | None
    confidence: float
    claude_explanation: str | None
    detected_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


class AnomalyAcknowledge(BaseModel):
    acknowledged_by: str


class AnomalyListResponse(BaseModel):
    total: int
    items: list[AnomalySchema]
