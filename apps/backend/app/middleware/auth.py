"""Firebase JWT verification middleware.

Verifies Bearer tokens on every protected request. Public keys are cached in
Redis for 60 minutes to avoid hammering Firebase JWKS endpoint.
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.config import get_settings
from app.redis_client import get_redis

settings = get_settings()

_FIREBASE_JWKS_URL = (
    "https://www.googleapis.com/service_accounts/v1/jwk/"
    "securetoken@system.gserviceaccount.com"
)
_JWKS_CACHE_KEY = "firebase:jwks"
_JWKS_CACHE_TTL = 3600  # 60 minutes

_bearer = HTTPBearer(auto_error=True)


class AuthenticatedUser:
    __slots__ = ("uid", "email", "tenant_id", "role")

    def __init__(
        self,
        uid: str,
        email: str | None,
        tenant_id: str | None,
        role: str,
    ) -> None:
        self.uid = uid
        self.email = email
        self.tenant_id = tenant_id
        self.role = role


async def _get_firebase_public_keys() -> dict[str, Any]:
    redis = await get_redis()
    cached = await redis.get(_JWKS_CACHE_KEY)
    if cached:
        return json.loads(cached)  # type: ignore[no-any-return]

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(_FIREBASE_JWKS_URL)
        response.raise_for_status()
        jwks = response.json()

    await redis.setex(_JWKS_CACHE_KEY, _JWKS_CACHE_TTL, json.dumps(jwks))
    return jwks  # type: ignore[no-any-return]


def _decode_token(token: str, jwks: dict[str, Any]) -> dict[str, Any]:
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")

    # Find the matching key in JWKS
    key = None
    for k in jwks.get("keys", []):
        if k.get("kid") == kid:
            key = k
            break

    if key is None:
        raise JWTError("No matching public key found for token kid")

    return jwt.decode(  # type: ignore[no-any-return]
        token,
        key,
        algorithms=["RS256"],
        audience=settings.firebase_project_id,
        issuer=f"https://securetoken.google.com/{settings.firebase_project_id}",
        options={"verify_exp": True, "verify_iat": True},
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> AuthenticatedUser:
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        jwks = await _get_firebase_public_keys()
        payload = _decode_token(token, jwks)
    except (JWTError, httpx.HTTPError, Exception):
        raise credentials_exception

    uid: str | None = payload.get("sub") or payload.get("user_id")
    if not uid:
        raise credentials_exception

    tenant_id = payload.get("tenant_id")  # set via custom claims
    if not tenant_id and settings.demo_mode:
        tenant_id = settings.demo_tenant_id

    return AuthenticatedUser(
        uid=uid,
        email=payload.get("email"),
        tenant_id=tenant_id,
        role=payload.get("role", "viewer"),
    )


# Shorthand dependency aliases
CurrentUser = Depends(get_current_user)
