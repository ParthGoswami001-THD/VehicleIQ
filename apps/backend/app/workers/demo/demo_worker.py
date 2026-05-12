"""Demo data service — Celery beat periodic task.

Generates realistic VSS signals for 8 demo vehicles and POSTs them to
POST /api/telemetry — the exact same endpoint a real mobile app uses.

This makes the demo pipeline identical to the production pipeline.
Switching to real data = set DEMO_MODE=false.
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

import httpx
import structlog

from app.workers.celery_app import celery_app
from app.workers.demo.fault_schedule import apply_fault_schedule
from app.workers.demo.vehicle_profiles import DEMO_VEHICLES

logger = structlog.get_logger(__name__)

# Track elapsed ticks since service startup (persisted in memory per worker process)
_start_time: float = time.monotonic()


def _current_tick() -> int:
    """Returns the number of 10-second ticks elapsed since service start."""
    return int((time.monotonic() - _start_time) / 10)


def _run_async(coro):  # type: ignore[no-untyped-def]
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="workers.demo.demo_worker.send_demo_telemetry",
    queue="demo",
    ignore_result=True,
)
def send_demo_telemetry() -> None:
    """Called every 10 seconds by Celery beat. Sends signals for all 8 vehicles."""
    from app.config import get_settings
    settings = get_settings()

    if not settings.demo_mode:
        return

    tick = _current_tick()
    _run_async(_post_all_vehicles(tick, settings))


async def _post_all_vehicles(tick: int, settings) -> None:  # type: ignore[no-untyped-def]
    # Obtain a service account JWT for the demo tenant
    token = await _get_demo_token(settings)
    now = datetime.now(timezone.utc)

    async with httpx.AsyncClient(
        base_url="http://localhost:8000",
        headers={"Authorization": f"Bearer {token}"},
        timeout=15.0,
    ) as client:
        for vin, vehicle in DEMO_VEHICLES.items():
            try:
                signals = vehicle.generate_normal(tick)
                signals = apply_fault_schedule(tick, vin, signals)

                payload = {
                    "vin": vin,
                    "signals": [
                        {
                            "path": path,
                            "value": value,
                            "unit": _unit_for_path(path),
                            "timestamp": now.isoformat(),
                        }
                        for path, value in signals.items()
                    ],
                }
                resp = await client.post("/api/v1/telemetry", json=payload)
                if resp.status_code != 200:
                    logger.warning(
                        "demo_telemetry_failed",
                        vin=vin,
                        status=resp.status_code,
                        tick=tick,
                    )
            except Exception as exc:
                logger.error("demo_vehicle_error", vin=vin, error=str(exc))


async def _get_demo_token(settings) -> str:  # type: ignore[no-untyped-def]
    """Return a cached service account token for the demo tenant.

    In production this would use Firebase Admin SDK to mint a custom token.
    For demo purposes we use a long-lived signed token stored in Redis.
    """
    import json
    from app.redis_client import get_redis

    redis = await get_redis()
    cached = await redis.get("demo:service_token")
    if cached:
        return cached

    # Mint a demo token via Firebase Admin SDK
    try:
        import firebase_admin
        from firebase_admin import auth as firebase_auth, credentials

        if not firebase_admin._apps:
            cred = credentials.Certificate(settings.firebase_service_account_path)
            firebase_admin.initialize_app(cred)

        custom_token = firebase_admin.auth.create_custom_token(
            settings.demo_service_account_uid,
            {"tenant_id": settings.demo_tenant_id, "role": "service"},
        )
        token = custom_token.decode() if isinstance(custom_token, bytes) else custom_token
    except Exception:
        # Fallback for local development without Firebase
        token = "demo-service-token-local"

    await redis.setex("demo:service_token", 3600, token)
    return token


@celery_app.task(
    name="workers.demo.demo_worker.warm_report_cache",
    ignore_result=True,
)
def warm_report_cache() -> None:
    """Pre-warm Claude report cache for all demo vehicles before a demo session."""
    from app.config import get_settings
    settings = get_settings()
    if not settings.demo_mode:
        return
    _run_async(_warm_all_reports())


async def _warm_all_reports() -> None:
    from app.agents.health_agent import generate_health_report
    from app.core.autotwin import get_twin

    for vin, vehicle in DEMO_VEHICLES.items():
        try:
            twin = get_twin(vin)
            await generate_health_report(
                vin=vin,
                health_score=vehicle.baseline_health,
                anomaly_count=0,
                twin_state=twin.component_scores(),
            )
        except Exception as exc:
            logger.warning("cache_warmup_failed", vin=vin, error=str(exc))


_PATH_UNITS: dict[str, str] = {
    "Vehicle.Speed": "km/h",
    "Vehicle.Powertrain.CombustionEngine.Speed": "rpm",
    "Vehicle.Powertrain.CombustionEngine.ECT": "degC",
    "Vehicle.OBD.ThrottlePosition": "percent",
    "Vehicle.OBD.EngineLoad": "percent",
    "Vehicle.Powertrain.FuelSystem.Level": "percent",
    "Vehicle.OBD.ControlModuleVoltage": "V",
    "Vehicle.Powertrain.CombustionEngine.MAF": "degC",
}


def _unit_for_path(path: str) -> str:
    return _PATH_UNITS.get(path, "")
