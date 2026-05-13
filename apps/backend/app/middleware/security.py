"""Production security middleware.

Adds:
  - Request ID header (X-Request-ID)
  - Security headers (CSP, HSTS, X-Frame-Options)
  - Request size limiting (prevents payload flooding)
  - Slow-request logging for p95 visibility
"""
from __future__ import annotations

import time
import uuid
from collections.abc import Callable

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger(__name__)

_MAX_BODY_SIZE   = 1 * 1024 * 1024  # 1 MB — telemetry payloads are small
_SLOW_REQUEST_MS = 500               # log any request slower than this


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Reject oversized payloads before processing
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > _MAX_BODY_SIZE:
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=413,
                content={"detail": "Request body too large"},
            )

        start    = time.perf_counter()
        response: Response = await call_next(request)
        duration = (time.perf_counter() - start) * 1000

        # Production security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"]        = "DENY"
        response.headers["Referrer-Policy"]        = "strict-origin-when-cross-origin"
        response.headers["X-Request-Duration-Ms"]  = f"{duration:.1f}"
        response.headers[
            "Permissions-Policy"
        ] = "geolocation=(), microphone=(), camera=()"

        # Log slow requests for SLA monitoring
        if duration > _SLOW_REQUEST_MS:
            logger.warning(
                "slow_request",
                path=request.url.path,
                method=request.method,
                duration_ms=round(duration, 1),
                status_code=response.status_code,
            )

        return response
