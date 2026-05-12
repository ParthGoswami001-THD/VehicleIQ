from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import NotFoundError
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.signal import VehicleSignal
from app.schemas.vehicle import SignalHistoryPoint, SignalHistoryResponse

router = APIRouter()

_RANGE_MAP = {
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}


@router.get("/{vin}/signals", response_model=SignalHistoryResponse)
async def get_signal_history(
    vin: str,
    path: str = Query(..., description="VSS signal path, e.g. Vehicle.Speed"),
    range: str = Query(default="24h", pattern="^(1h|24h|7d|30d)$"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SignalHistoryResponse:
    """Time-series signal history for a specific VSS path."""
    vin = vin.upper()
    since = datetime.now(timezone.utc) - _RANGE_MAP[range]

    result = await db.execute(
        select(VehicleSignal)
        .where(
            VehicleSignal.vin == vin,
            VehicleSignal.path == path,
            VehicleSignal.time >= since,
        )
        .order_by(VehicleSignal.time.asc())
        .limit(10_000)
    )
    signals = result.scalars().all()

    return SignalHistoryResponse(
        vin=vin,
        path=path,
        range=range,
        points=[
            SignalHistoryPoint(
                time=s.time,
                value=s.value,
                is_anomaly=s.is_anomaly,
                severity=s.severity,
            )
            for s in signals
        ],
    )
