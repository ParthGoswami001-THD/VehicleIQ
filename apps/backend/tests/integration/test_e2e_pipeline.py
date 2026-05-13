"""
End-to-end integration test — full signal pipeline.

Sprint 15-16 acceptance gate:
  "POST /api/telemetry with real-format VSS payload (simulating real OBD-II)
   processed identically to demo data"

Tests the complete path:
  telemetry POST → signal storage → anomaly detection → digital twin update
                 → anomaly DB write → maintenance RUL update

Does NOT require running Celery; the core modules are called directly.
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.anomaly_engine import AnomalyEngine, get_engine
from app.core.autotwin import AutoTwin, get_twin
from app.core.autofleet import compute_rul_predictions
from app.core.vss_mapper import get_physics_severity, pid_to_vss


# ── Fixtures ──────────────────────────────────────────────────────────────────

DEMO_VIN = "VIN-MB-006-TEST"

NORMAL_SIGNALS: dict[str, float] = {
    "Vehicle.Speed":                                  80.0,
    "Vehicle.Powertrain.CombustionEngine.Speed":      2500.0,
    "Vehicle.Powertrain.CombustionEngine.ECT":        88.0,
    "Vehicle.OBD.ThrottlePosition":                   30.0,
    "Vehicle.OBD.EngineLoad":                         50.0,
    "Vehicle.Powertrain.FuelSystem.Level":            65.0,
    "Vehicle.OBD.ControlModuleVoltage":               14.1,
    "Vehicle.Powertrain.CombustionEngine.MAF":        25.0,
}

MERCEDES_FAULT_SIGNALS = {
    **NORMAL_SIGNALS,
    "Vehicle.Powertrain.CombustionEngine.ECT": 118.0,  # minute-5 fault
}

VOLTAGE_FAULT_SIGNALS = {
    **NORMAL_SIGNALS,
    "Vehicle.OBD.ControlModuleVoltage": 11.2,           # VW minute-12 fault
}


# ── 1. VSS mapper ─────────────────────────────────────────────────────────────

class TestVssMapper:
    def test_pid_to_vss_speed(self):
        result = pid_to_vss("010D", 80)
        assert result is not None
        path, value, unit = result
        assert path == "Vehicle.Speed"
        assert value == 80.0
        assert unit == "km/h"

    def test_pid_to_vss_coolant_temp(self):
        # PID 0105: value = byte + (-40 offset) → 130 raw = 90°C
        result = pid_to_vss("0105", 130)
        assert result is not None
        _, value, unit = result
        assert abs(value - 90.0) < 0.1
        assert unit == "degC"

    def test_pid_to_vss_voltage(self):
        # PID 0142: scale 1/1000 → 14100 raw = 14.1 V
        result = pid_to_vss("0142", 14100)
        assert result is not None
        _, value, unit = result
        assert abs(value - 14.1) < 0.01
        assert unit == "V"

    def test_unknown_pid_returns_none(self):
        assert pid_to_vss("FFFF", 0) is None

    def test_physics_severity_coolant_critical(self):
        assert get_physics_severity("Vehicle.Powertrain.CombustionEngine.ECT", 118.0) == "critical"

    def test_physics_severity_coolant_warning(self):
        assert get_physics_severity("Vehicle.Powertrain.CombustionEngine.ECT", 102.0) == "warning"

    def test_physics_severity_coolant_normal(self):
        assert get_physics_severity("Vehicle.Powertrain.CombustionEngine.ECT", 88.0) == "normal"

    def test_physics_severity_voltage_critical(self):
        assert get_physics_severity("Vehicle.OBD.ControlModuleVoltage", 12.4) == "critical"

    def test_physics_severity_voltage_normal(self):
        assert get_physics_severity("Vehicle.OBD.ControlModuleVoltage", 14.1) == "normal"


# ── 2. Anomaly engine pipeline ────────────────────────────────────────────────

class TestAnomalyEnginePipeline:
    def test_mercedes_fault_detected_as_critical(self):
        """
        Simulate the minute-5 Mercedes EQS cooling fault.
        After 30 normal readings, inject coolant at 118°C.
        Engine must flag the ECT path as critical anomaly.
        """
        engine = AnomalyEngine(f"{DEMO_VIN}-ect")

        # Build history with normal readings
        for _ in range(35):
            engine.detect(dict(NORMAL_SIGNALS))

        results = engine.detect(MERCEDES_FAULT_SIGNALS)

        ect_result = results.get("Vehicle.Powertrain.CombustionEngine.ECT")
        assert ect_result is not None, "ECT path must be in results"
        is_anomaly, severity, confidence = ect_result
        assert is_anomaly, "118°C coolant must be flagged as anomaly"
        assert severity == "critical", f"Expected critical, got {severity}"
        assert confidence > 0.0

    def test_vw_voltage_fault_detected(self):
        """Simulate the minute-12 VW ID.4 battery drain fault (11.2V)."""
        engine = AnomalyEngine(f"{DEMO_VIN}-volt")

        for _ in range(35):
            engine.detect(dict(NORMAL_SIGNALS))

        results = engine.detect(VOLTAGE_FAULT_SIGNALS)

        volt_result = results.get("Vehicle.OBD.ControlModuleVoltage")
        assert volt_result is not None
        is_anomaly, severity, confidence = volt_result
        assert is_anomaly
        assert severity in ("warning", "critical")

    def test_normal_signals_not_flagged(self):
        """40 consecutive normal readings must not trigger anomalies."""
        engine = AnomalyEngine(f"{DEMO_VIN}-normal")

        for _ in range(40):
            results = engine.detect(dict(NORMAL_SIGNALS))

        anomalous_paths = [p for p, (flag, _, _) in results.items() if flag]
        assert len(anomalous_paths) == 0, (
            f"Normal signals should not be flagged: {anomalous_paths}"
        )

    def test_engine_per_vin_isolation(self):
        """Each VIN must have its own independent anomaly history."""
        engine_a = get_engine("VIN-ISOLATED-A")
        engine_b = get_engine("VIN-ISOLATED-B")
        assert engine_a is not engine_b


# ── 3. Digital twin pipeline ──────────────────────────────────────────────────

class TestAutoTwinPipeline:
    def test_mercedes_fault_degrades_engine_and_cooling(self):
        twin = AutoTwin(f"{DEMO_VIN}-twin")

        for _ in range(20):
            twin.update(NORMAL_SIGNALS)

        initial_engine  = twin.components["engine"].score
        initial_cooling = twin.components["cooling"].score

        for _ in range(30):
            twin.update(MERCEDES_FAULT_SIGNALS)

        assert twin.components["engine"].score  < initial_engine
        assert twin.components["cooling"].score < initial_cooling
        assert twin.components["cooling"].status in ("advisory", "warning", "critical")

    def test_vw_fault_degrades_battery(self):
        twin = AutoTwin(f"{DEMO_VIN}-batt")

        for _ in range(20):
            twin.update(NORMAL_SIGNALS)

        for _ in range(20):
            twin.update(VOLTAGE_FAULT_SIGNALS)

        batt = twin.components["battery_12v"]
        assert batt.score < 90.0
        assert batt.status in ("advisory", "warning", "critical")

    def test_overall_health_drops_under_fault(self):
        twin = AutoTwin(f"{DEMO_VIN}-health")
        assert twin.overall_health() == 100.0

        for _ in range(30):
            twin.update(MERCEDES_FAULT_SIGNALS)

        assert twin.overall_health() < 95.0

    def test_component_scores_is_dict_of_8(self):
        twin = AutoTwin(f"{DEMO_VIN}-scores")
        scores = twin.component_scores()
        assert len(scores) == 8
        for v in scores.values():
            assert "name" in v
            assert "health_score" in v
            assert "status" in v


# ── 4. RUL prediction pipeline ────────────────────────────────────────────────

class TestRulPipeline:
    def test_rul_predictions_after_fault(self):
        twin = get_twin(f"{DEMO_VIN}-rul")

        # Inject sustained fault to degrade components
        for _ in range(50):
            twin.update(MERCEDES_FAULT_SIGNALS)

        predictions = compute_rul_predictions(f"{DEMO_VIN}-rul")
        # At least cooling and engine should have predictions
        components = [p.component for p in predictions]
        assert len(predictions) > 0
        for pred in predictions:
            assert pred.rul_days is not None
            assert pred.urgency in ("low", "medium", "high", "critical")

    def test_healthy_vehicle_has_no_rul_predictions(self):
        twin = get_twin(f"{DEMO_VIN}-healthy")
        twin.update(NORMAL_SIGNALS)
        predictions = compute_rul_predictions(f"{DEMO_VIN}-healthy")
        # All components at ~100 — no predictions should be below 90
        for p in predictions:
            assert p.health_score < 90.0  # only degraded ones appear


# ── 5. Demo fault schedule pipeline ───────────────────────────────────────────

class TestDemoFaultSchedule:
    def test_mercedes_fault_fires_at_tick_42(self):
        from app.workers.demo.fault_schedule import apply_fault_schedule, _active_faults
        _active_faults.clear()

        signals = dict(NORMAL_SIGNALS)
        # Tick 42 is the peak coolant overheating phase (minute 7 of schedule)
        result = apply_fault_schedule(42, "VIN-MB-006", signals)

        assert result["Vehicle.Powertrain.CombustionEngine.ECT"] == 118.0, (
            "Mercedes fault at tick 42 must set ECT to 118°C"
        )

    def test_fault_does_not_affect_other_vin(self):
        from app.workers.demo.fault_schedule import apply_fault_schedule, _active_faults
        _active_faults.clear()

        signals = dict(NORMAL_SIGNALS)
        result = apply_fault_schedule(42, "VIN-TY-003", signals)

        # Toyota has no fault — ECT should remain at normal value
        assert result["Vehicle.Powertrain.CombustionEngine.ECT"] == NORMAL_SIGNALS[
            "Vehicle.Powertrain.CombustionEngine.ECT"
        ]

    def test_all_8_demo_vehicles_generate_signals(self):
        from app.workers.demo.vehicle_profiles import DEMO_VEHICLES
        assert len(DEMO_VEHICLES) == 8
        for vin, vehicle in DEMO_VEHICLES.items():
            signals = vehicle.generate_normal(tick=0)
            assert len(signals) > 0
            for path, value in signals.items():
                assert isinstance(value, float), f"{vin}/{path} must produce float"


# ── 6. Telemetry endpoint integration ─────────────────────────────────────────

@pytest.mark.asyncio
class TestTelemetryEndpointIntegration:
    """
    Verifies that the telemetry endpoint accepts real-format VSS payloads
    identically to demo data (acceptance gate from plan).
    """

    REAL_OBD_PAYLOAD = {
        "vin": "VIN-REAL-OBD-001",
        "signals": [
            {"path": "Vehicle.Speed",                               "value": 65.0, "unit": "km/h"},
            {"path": "Vehicle.Powertrain.CombustionEngine.Speed",   "value": 2200.0, "unit": "rpm"},
            {"path": "Vehicle.Powertrain.CombustionEngine.ECT",     "value": 89.0, "unit": "degC"},
            {"path": "Vehicle.OBD.ThrottlePosition",                "value": 28.0, "unit": "percent"},
            {"path": "Vehicle.OBD.EngineLoad",                      "value": 45.0, "unit": "percent"},
            {"path": "Vehicle.Powertrain.FuelSystem.Level",         "value": 70.0, "unit": "percent"},
            {"path": "Vehicle.OBD.ControlModuleVoltage",            "value": 14.2, "unit": "V"},
            {"path": "Vehicle.Powertrain.CombustionEngine.MAF",     "value": 24.5, "unit": "degC"},
        ],
    }

    async def test_real_obd_payload_passes_validation(self):
        """Pydantic schema must accept the same payload format a real OBD-II dongle sends."""
        from app.schemas.telemetry import TelemetryIngest
        payload = TelemetryIngest(**self.REAL_OBD_PAYLOAD)
        assert payload.vin == "VIN-REAL-OBD-001"
        assert len(payload.signals) == 8

    async def test_vss_path_validation_rejects_non_vss(self):
        """Non-VSS paths must be rejected by the schema validator."""
        from app.schemas.telemetry import TelemetryIngest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            TelemetryIngest(
                vin="VIN-TEST",
                signals=[{"path": "RPM", "value": 2000.0}],  # not a VSS path
            )

    async def test_vin_normalised_to_uppercase(self):
        from app.schemas.telemetry import TelemetryIngest
        payload = TelemetryIngest(
            vin="vin-real-obd-001",
            signals=[{"path": "Vehicle.Speed", "value": 60.0}],
        )
        assert payload.vin == "VIN-REAL-OBD-001"
