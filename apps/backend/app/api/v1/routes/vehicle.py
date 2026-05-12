from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import ForbiddenError, NotFoundError
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.anomaly import Anomaly
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleSchema

router = APIRouter()


async def _get_vehicle_scoped(
    vin: str,
    current_user: AuthenticatedUser,
    db: AsyncSession,
) -> Vehicle:
    result = await db.execute(select(Vehicle).where(Vehicle.vin == vin))
    vehicle = result.scalar_one_or_none()
    if vehicle is None:
        raise NotFoundError(f"Vehicle {vin} not found")
    if current_user.tenant_id and str(vehicle.tenant_id) != current_user.tenant_id:
        raise ForbiddenError("Access denied to this vehicle")
    return vehicle


@router.get("/{vin}", response_model=VehicleSchema)
async def get_vehicle(
    vin: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> VehicleSchema:
    """Full vehicle detail: twin state, latest signals, open anomalies, maintenance items."""
    vehicle = await _get_vehicle_scoped(vin.upper(), current_user, db)

    open_count_result = await db.execute(
        select(func.count(Anomaly.id))
        .where(Anomaly.vin == vehicle.vin, Anomaly.resolved_at.is_(None))
    )
    open_count = open_count_result.scalar_one() or 0

    return VehicleSchema(
        vin=vehicle.vin,
        oem=vehicle.oem,
        model=vehicle.model,
        year=vehicle.year,
        health_score=vehicle.health_score,
        last_seen=vehicle.last_seen,
        twin_state=vehicle.twin_state,
        open_anomaly_count=open_count,
        is_demo=vehicle.is_demo,
    )
