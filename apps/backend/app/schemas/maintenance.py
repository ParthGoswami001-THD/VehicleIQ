from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class MaintenanceSchema(BaseModel):
    id: uuid.UUID
    vin: str
    component: str
    rul_days: int | None
    urgency: str
    basis: str | None
    health_score: float | None
    created_at: datetime

    model_config = {"from_attributes": True}
