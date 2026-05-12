from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.notification import Notification
from app.models.user import User

router = APIRouter()


@router.get("")
async def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    user_result = await db.execute(select(User).where(User.firebase_uid == current_user.uid))
    user = user_result.scalar_one_or_none()
    if user is None:
        return []

    query = select(Notification).where(Notification.user_id == user.id).order_by(
        Notification.created_at.desc()
    )
    if unread_only:
        query = query.where(Notification.read_at.is_(None))

    result = await db.execute(query.limit(limit))
    notifications = result.scalars().all()

    return [
        {
            "id": str(n.id),
            "type": n.type,
            "payload": n.payload,
            "sent_at": n.sent_at.isoformat() if n.sent_at else None,
            "read_at": n.read_at.isoformat() if n.read_at else None,
        }
        for n in notifications
    ]


@router.post("/{notification_id}/read")
async def mark_read(
    notification_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Notification).where(Notification.id == notification_id))
    notification = result.scalar_one_or_none()
    if notification and notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        await db.flush()
    return {"ok": True}
