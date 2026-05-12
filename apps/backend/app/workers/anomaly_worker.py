"""Celery anomaly detection worker.

Triggered by POST /api/telemetry after every signal batch.
Runs the ML ensemble, updates digital twin, writes anomalies to DB,
and broadcasts via WebSocket within 500ms target.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


def _run_async(coro):  # type: ignore[no-untyped-def]
    """Run an async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="workers.anomaly_worker.run_anomaly_detection",
    bind=True,
    max_retries=3,
    default_retry_delay=2,
    queue="anomaly",
)
def run_anomaly_detection(self, vin: str, signal_count: int) -> dict:  # type: ignore[no-untyped-def]
    try:
        return _run_async(_detect_and_broadcast(vin))
    except Exception as exc:
        logger.error("anomaly_worker_failed", vin=vin, error=str(exc))
        raise self.retry(exc=exc)


async def _detect_and_broadcast(vin: str) -> dict:
    from sqlalchemy import select, update
    from app.database import get_db_context
    from app.models.signal import VehicleSignal
    from app.models.vehicle import Vehicle
    from app.models.anomaly import Anomaly
    from app.core.anomaly_engine import get_engine
    from app.core.autotwin import get_twin
    from app.core.autofleet import compute_rul_predictions
    from app.agents.repair_agent import generate_repair_recommendation
    from app.websocket.manager import broadcast_anomaly, broadcast_health_update

    async with get_db_context() as db:
        # Fetch the 50 most recent signals for this vehicle
        since_result = await db.execute(
            select(VehicleSignal)
            .where(VehicleSignal.vin == vin)
            .order_by(VehicleSignal.time.desc())
            .limit(50)
        )
        recent_signals = since_result.scalars().all()

        if not recent_signals:
            return {"vin": vin, "anomalies_detected": 0}

        # Build signal snapshot {path: latest_value}
        signals: dict[str, float] = {}
        for sig in recent_signals:
            if sig.path not in signals:
                signals[sig.path] = sig.value

        # Run ensemble
        engine = get_engine(vin)
        results = engine.detect(signals)

        # Update digital twin
        twin = get_twin(vin)
        twin.update(signals)
        twin_state = twin.component_scores()
        overall_health = twin.overall_health()

        # Update vehicle health score and twin state
        await db.execute(
            update(Vehicle)
            .where(Vehicle.vin == vin)
            .values(health_score=overall_health, twin_state=twin_state)
        )

        anomalies_saved = []
        for path, (is_anomaly, severity, confidence) in results.items():
            if not is_anomaly or severity == "normal":
                continue

            value = signals.get(path)
            fault_type = _classify_fault(path, value)

            anomaly = Anomaly(
                vin=vin,
                path=path,
                severity=severity,
                fault_type=fault_type,
                value=value,
                confidence=confidence,
                detected_at=datetime.now(timezone.utc),
            )
            db.add(anomaly)
            await db.flush()  # get the generated ID

            # Mark the signals as anomalous in the hypertable
            await db.execute(
                update(VehicleSignal)
                .where(
                    VehicleSignal.vin == vin,
                    VehicleSignal.path == path,
                )
                .values(is_anomaly=True, severity=severity, confidence=confidence)
            )

            anomaly_dict = {
                "id": str(anomaly.id),
                "vin": vin,
                "path": path,
                "severity": severity,
                "fault_type": fault_type,
                "value": value,
                "confidence": confidence,
                "detected_at": anomaly.detected_at.isoformat(),
            }

            # Fire-and-forget: generate Claude explanation async
            try:
                vehicle_result = await db.execute(
                    select(Vehicle).where(Vehicle.vin == vin)
                )
                vehicle = vehicle_result.scalar_one_or_none()
                repair = await generate_repair_recommendation(
                    fault_type=fault_type,
                    component=_component_from_path(path),
                    severity=severity,
                    vehicle_oem=vehicle.oem if vehicle else None,
                    vehicle_model=vehicle.model if vehicle else None,
                )
                explanation = repair.get("description", "")
                anomaly.claude_explanation = explanation
                anomaly.claude_repair_json = json.dumps(repair)
                anomaly_dict["claude_explanation"] = explanation
            except Exception as exc:
                logger.warning("claude_explanation_failed", vin=vin, error=str(exc))

            anomalies_saved.append(anomaly_dict)

        await db.commit()

    # Broadcast outside of DB transaction
    for anomaly_dict in anomalies_saved:
        await broadcast_anomaly(vin, anomaly_dict)

    await broadcast_health_update(vin, overall_health, twin_state)

    # Update maintenance records
    await _update_maintenance(vin)

    logger.info(
        "anomaly_detection_complete",
        vin=vin,
        anomalies=len(anomalies_saved),
        health_score=overall_health,
    )
    return {"vin": vin, "anomalies_detected": len(anomalies_saved)}


async def _update_maintenance(vin: str) -> None:
    from app.database import get_db_context
    from app.core.autofleet import compute_rul_predictions
    from app.models.maintenance import MaintenanceRecord
    from sqlalchemy import delete

    predictions = compute_rul_predictions(vin)
    if not predictions:
        return

    async with get_db_context() as db:
        # Replace all maintenance records for this vehicle
        await db.execute(delete(MaintenanceRecord).where(MaintenanceRecord.vin == vin))
        for pred in predictions:
            db.add(MaintenanceRecord(
                vin=vin,
                component=pred.component,
                rul_days=pred.rul_days,
                urgency=pred.urgency,
                basis=pred.basis,
                health_score=pred.health_score,
            ))


def _classify_fault(path: str, value: float | None) -> str:
    mapping = {
        "Vehicle.Powertrain.CombustionEngine.ECT": "engine_overheating",
        "Vehicle.OBD.ControlModuleVoltage": "voltage_fault",
        "Vehicle.Powertrain.CombustionEngine.Speed": "rpm_spike",
        "Vehicle.OBD.EngineLoad": "engine_overload",
        "Vehicle.OBD.ThrottlePosition": "throttle_anomaly",
        "Vehicle.Powertrain.FuelSystem.Level": "fuel_level_critical",
        "Vehicle.Speed": "speed_anomaly",
    }
    return mapping.get(path, "signal_anomaly")


def _component_from_path(path: str) -> str:
    if "ECT" in path or "CombustionEngine" in path:
        return "Engine"
    if "Voltage" in path or "ControlModule" in path:
        return "12V Battery"
    if "Throttle" in path:
        return "Fuel System"
    if "FuelSystem" in path:
        return "Fuel System"
    return "Unknown Component"
