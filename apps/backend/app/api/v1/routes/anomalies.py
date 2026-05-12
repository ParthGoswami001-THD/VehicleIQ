from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import NotFoundError
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.anomaly import Anomaly
from app.schemas.anomaly import AnomalyAcknowledge, AnomalyListResponse, AnomalySchema

router = APIRouter()


@router.get("", response_model=AnomalyListResponse)
async def list_anomalies(
    severity: str | None = Query(default=None, pattern="^(advisory|warning|critical)$"),
    resolved: bool = Query(default=False),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnomalyListResponse:
    query = select(Anomaly).order_by(Anomaly.detected_at.desc())

    if not resolved:
        query = query.where(Anomaly.resolved_at.is_(None))
    if severity:
        query = query.where(Anomaly.severity == severity)

    count_result = await db.execute(query)
    total = len(count_result.scalars().all())

    result = await db.execute(query.limit(limit).offset(offset))
    items = result.scalars().all()

    return AnomalyListResponse(
        total=total,
        items=[AnomalySchema.model_validate(a) for a in items],
    )


@router.get("/{vin}", response_model=AnomalyListResponse)
async def list_vehicle_anomalies(
    vin: str,
    severity: str | None = Query(default=None),
    resolved: bool = Query(default=False),
    limit: int = Query(default=50, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnomalyListResponse:
    query = (
        select(Anomaly)
        .where(Anomaly.vin == vin.upper())
        .order_by(Anomaly.detected_at.desc())
    )
    if not resolved:
        query = query.where(Anomaly.resolved_at.is_(None))
    if severity:
        query = query.where(Anomaly.severity == severity)

    result = await db.execute(query.limit(limit))
    items = result.scalars().all()

    return AnomalyListResponse(
        total=len(items),
        items=[AnomalySchema.model_validate(a) for a in items],
    )


@router.patch("/{anomaly_id}/acknowledge", response_model=AnomalySchema)
async def acknowledge_anomaly(
    anomaly_id: uuid.UUID,
    body: AnomalyAcknowledge,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnomalySchema:
    result = await db.execute(select(Anomaly).where(Anomaly.id == anomaly_id))
    anomaly = result.scalar_one_or_none()
    if anomaly is None:
        raise NotFoundError("Anomaly not found")

    anomaly.acknowledged_by = body.acknowledged_by
    await db.flush()
    return AnomalySchema.model_validate(anomaly)
