from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.auth import AuthVerifyResponse

router = APIRouter()


@router.post("/verify", response_model=AuthVerifyResponse)
async def verify_token(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AuthVerifyResponse:
    """Verify Firebase JWT, create user on first login, return tenant context."""
    result = await db.execute(select(User).where(User.firebase_uid == current_user.uid))
    db_user = result.scalar_one_or_none()
    is_new = db_user is None

    if is_new:
        # Resolve or create tenant
        tenant_id_str = current_user.tenant_id
        if tenant_id_str:
            tenant_id = uuid.UUID(tenant_id_str)
        else:
            # Create a personal tenant for new users
            tenant = Tenant(name=current_user.email or current_user.uid, plan="free")
            db.add(tenant)
            await db.flush()
            tenant_id = tenant.id

        db_user = User(
            tenant_id=tenant_id,
            firebase_uid=current_user.uid,
            email=current_user.email,
            role=current_user.role,
        )
        db.add(db_user)
        await db.flush()

    return AuthVerifyResponse(
        uid=current_user.uid,
        email=current_user.email,
        tenant_id=str(db_user.tenant_id),
        role=db_user.role,
        is_new_user=is_new,
    )
