"""POST /api/v1/telemetry — hot path.

Validates VSS payload → bulk-inserts to TimescaleDB → queues anomaly task.
Target: p95 < 100ms for 50-signal payloads.
"""
from __future__ import annotations

from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.vehicle import Vehicle
from app.models.signal import VehicleSignal
from app.schemas.telemetry import TelemetryIngest, TelemetryResponse
from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)
settings = get_settings()
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("", response_model=TelemetryResponse)
@limiter.limit(f"{settings.telemetry_rate_limit_per_minute}/minute")
async def ingest_telemetry(
    request: Request,
    payload: TelemetryIngest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TelemetryResponse:
    now = datetime.now(timezone.utc)
    vin = payload.vin

    # Upsert vehicle record
    result = await db.execute(select(Vehicle).where(Vehicle.vin == vin))
    vehicle = result.scalar_one_or_none()

    if vehicle is None:
        import uuid
        tenant_id = (
            uuid.UUID(current_user.tenant_id)
            if current_user.tenant_id
            else uuid.UUID(settings.demo_tenant_id)
        )
        vehicle = Vehicle(
            vin=vin,
            tenant_id=tenant_id,
            health_score=100.0,
            last_seen=now,
            is_demo=settings.demo_mode,
        )
        db.add(vehicle)
        await db.flush()
    else:
        await db.execute(
            update(Vehicle)
            .where(Vehicle.vin == vin)
            .values(last_seen=now)
        )

    # Bulk-insert signals using ON CONFLICT DO NOTHING for idempotency
    rows = [
        {
            "time": sig.timestamp or now,
            "vin": vin,
            "path": sig.path,
            "value": sig.value,
            "unit": sig.unit,
            "is_anomaly": False,
            "severity": "normal",
            "confidence": 1.0,
        }
        for sig in payload.signals
    ]

    stmt = pg_insert(VehicleSignal).values(rows).on_conflict_do_nothing()
    await db.execute(stmt)

    # Queue anomaly detection task asynchronously — non-blocking
    task = celery_app.send_task(
        "workers.anomaly_worker.run_anomaly_detection",
        kwargs={"vin": vin, "signal_count": len(rows)},
        priority=5,
    )

    logger.info("telemetry_ingested", vin=vin, signal_count=len(rows), task_id=task.id)

    return TelemetryResponse(
        vin=vin,
        signals_accepted=len(rows),
        health_score=vehicle.health_score,
        anomaly_detected=False,
        task_id=task.id,
    )
