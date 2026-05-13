
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import ForbiddenError
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.anomaly import Anomaly
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.vehicle import FleetVehicleSummary

router = APIRouter()


@router.get("", response_model=list[FleetVehicleSummary])
async def get_fleet(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[FleetVehicleSummary]:
    """Return all vehicles for the authenticated tenant with latest health scores."""
    tenant_id = await _resolve_tenant_id(current_user, db)
    await db.execute(
        text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
        {"tenant_id": str(tenant_id)},
    )

    # Subquery: open anomaly count + max severity per vehicle
    open_anomalies = (
        select(
            Anomaly.vin,
            func.count(Anomaly.id).label("open_count"),
            func.max(Anomaly.severity).label("severity_max"),
        )
        .where(Anomaly.resolved_at.is_(None))
        .group_by(Anomaly.vin)
        .subquery()
    )

    query = (
        select(
            Vehicle.vin,
            Vehicle.oem,
            Vehicle.model,
            Vehicle.health_score,
            Vehicle.last_seen,
            func.coalesce(open_anomalies.c.open_count, 0).label("open_anomaly_count"),
            open_anomalies.c.severity_max,
        )
        .outerjoin(open_anomalies, Vehicle.vin == open_anomalies.c.vin)
        .order_by(Vehicle.health_score.asc())
        .limit(limit)
        .offset(offset)
    )

    query = query.where(Vehicle.tenant_id == tenant_id)

    result = await db.execute(query)
    rows = result.mappings().all()

    return [
        FleetVehicleSummary(
            vin=row["vin"],
            oem=row["oem"],
            model=row["model"],
            health_score=row["health_score"],
            last_seen=row["last_seen"],
            open_anomaly_count=row["open_anomaly_count"],
            severity_max=row["severity_max"],
        )
        for row in rows
    ]


async def _resolve_tenant_id(current_user: AuthenticatedUser, db: AsyncSession) -> uuid.UUID:
    if current_user.tenant_id:
        return uuid.UUID(current_user.tenant_id)

    result = await db.execute(select(User.tenant_id).where(User.firebase_uid == current_user.uid))
    tenant_id = result.scalar_one_or_none()
    if tenant_id is None:
        raise ForbiddenError("Tenant not resolved for authenticated user")
    return tenant_id
