"""Unit tests for the anomaly detection ensemble."""
from __future__ import annotations

import pytest

from app.core.anomaly_engine import AnomalyEngine, SignalBuffer


class TestSignalBuffer:
    def test_z_score_insufficient_data(self):
        buf = SignalBuffer()
        buf.push(1.0)
        buf.push(2.0)
        assert buf.z_score(5.0) == 0.0

    def test_z_score_detects_outlier(self):
        buf = SignalBuffer()
        for v in [10.0] * 20:
            buf.push(v)
        z = buf.z_score(100.0)  # massively different
        assert z > 3.0

    def test_z_score_zero_for_constant(self):
        buf = SignalBuffer()
        for _ in range(20):
            buf.push(42.0)
        assert buf.z_score(42.0) == 0.0


class TestAnomalyEngine:
    def test_no_anomaly_on_normal_signals(self):
        engine = AnomalyEngine("TEST-VIN")
        signals = {
            "Vehicle.Powertrain.CombustionEngine.ECT": 90.0,
            "Vehicle.OBD.ControlModuleVoltage": 14.0,
            "Vehicle.Powertrain.CombustionEngine.Speed": 2000.0,
            "Vehicle.OBD.EngineLoad": 50.0,
            "Vehicle.Speed": 80.0,
            "Vehicle.OBD.ThrottlePosition": 30.0,
            "Vehicle.Powertrain.FuelSystem.Level": 60.0,
            "Vehicle.Powertrain.CombustionEngine.MAF": 25.0,
        }
        # Populate history first — ML models need samples
        for _ in range(30):
            engine.detect(dict(signals))

        results = engine.detect(signals)
        anomalies = [(p, r) for p, r in results.items() if r[0]]
        assert len(anomalies) == 0, f"Unexpected anomalies on normal signals: {anomalies}"

    def test_detects_critical_overheating(self):
        engine = AnomalyEngine("TEST-VIN-HOT")
        normal_signals = {
            "Vehicle.Powertrain.CombustionEngine.ECT": 90.0,
            "Vehicle.OBD.ControlModuleVoltage": 14.0,
            "Vehicle.Powertrain.CombustionEngine.Speed": 2000.0,
            "Vehicle.OBD.EngineLoad": 50.0,
            "Vehicle.Speed": 80.0,
            "Vehicle.OBD.ThrottlePosition": 30.0,
            "Vehicle.Powertrain.FuelSystem.Level": 60.0,
            "Vehicle.Powertrain.CombustionEngine.MAF": 25.0,
        }
        # Build up history
        for _ in range(30):
            engine.detect(dict(normal_signals))

        # Now inject overheating
        hot_signals = dict(normal_signals)
        hot_signals["Vehicle.Powertrain.CombustionEngine.ECT"] = 118.0

        results = engine.detect(hot_signals)
        ect_result = results.get("Vehicle.Powertrain.CombustionEngine.ECT")
        assert ect_result is not None
        is_anomaly, severity, confidence = ect_result
        assert is_anomaly
        assert severity == "critical"

    def test_severity_mapping_voltage_warning(self):
        from app.core.vss_mapper import get_physics_severity
        assert get_physics_severity("Vehicle.OBD.ControlModuleVoltage", 12.6) == "warning"
        assert get_physics_severity("Vehicle.OBD.ControlModuleVoltage", 12.4) == "critical"
        assert get_physics_severity("Vehicle.OBD.ControlModuleVoltage", 14.0) == "normal"
