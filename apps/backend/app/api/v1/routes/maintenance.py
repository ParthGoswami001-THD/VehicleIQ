from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.maintenance import MaintenanceRecord
from app.schemas.maintenance import MaintenanceSchema

router = APIRouter()


@router.get("", response_model=list[MaintenanceSchema])
async def list_maintenance(
    vin: str | None = Query(default=None),
    urgency: str | None = Query(default=None, pattern="^(low|medium|high|critical)$"),
    limit: int = Query(default=50, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MaintenanceSchema]:
    query = select(MaintenanceRecord).order_by(MaintenanceRecord.rul_days.asc().nulls_last())
    if vin:
        query = query.where(MaintenanceRecord.vin == vin.upper())
    if urgency:
        query = query.where(MaintenanceRecord.urgency == urgency)

    result = await db.execute(query.limit(limit))
    return [MaintenanceSchema.model_validate(r) for r in result.scalars().all()]
