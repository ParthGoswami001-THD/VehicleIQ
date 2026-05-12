from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import sentry_sdk
import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.database import engine
from app.exceptions import VehicleIQError, unhandled_exception_handler, vehicleiq_exception_handler
from app.middleware.logging import RequestLoggingMiddleware, configure_logging
from app.models.base import Base
from app.redis_client import close_redis, get_redis

logger = structlog.get_logger(__name__)
settings = get_settings()


def create_limiter() -> Limiter:
    return Limiter(key_func=get_remote_address, default_limits=["1000/minute"])


limiter = create_limiter()


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[type-arg]
    configure_logging(settings.log_level)

    if settings.sentry_dsn:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.app_env,
            traces_sample_rate=0.1 if settings.is_production else 1.0,
            profiles_sample_rate=0.1 if settings.is_production else 0.0,
            send_default_pii=False,
        )

    # Verify Redis connectivity
    redis = await get_redis()
    await redis.ping()
    logger.info("redis_connected")

    logger.info("startup_complete", env=settings.app_env, demo_mode=settings.demo_mode)
    yield

    await close_redis()
    await engine.dispose()
    logger.info("shutdown_complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="VehicleIQ API",
        description="Universal SDV Health Platform — REST API",
        version="1.0.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # ── Middleware (outermost → innermost) ────────────────────────────────────
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Rate limiting ─────────────────────────────────────────────────────────
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

    # ── Custom exception handlers ─────────────────────────────────────────────
    app.add_exception_handler(VehicleIQError, vehicleiq_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)  # type: ignore[arg-type]

    # ── Routes ────────────────────────────────────────────────────────────────
    from app.api.v1.router import api_router
    app.include_router(api_router, prefix="/api/v1")

    # ── Health check (no auth, no rate limit) ─────────────────────────────────
    @app.get("/api/health", tags=["health"], include_in_schema=False)
    async def health(request: Request) -> dict[str, Any]:
        redis = await get_redis()
        redis_ok = await redis.ping()
        return {
            "status": "ok",
            "env": settings.app_env,
            "redis": "ok" if redis_ok else "error",
        }

    return app


app = create_app()
