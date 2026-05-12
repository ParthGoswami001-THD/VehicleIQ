"""Unit tests for AutoTwin digital twin component health scoring."""
from __future__ import annotations

import pytest

from app.core.autotwin import AutoTwin


NORMAL_SIGNALS = {
    "Vehicle.Speed": 80.0,
    "Vehicle.Powertrain.CombustionEngine.Speed": 2500.0,
    "Vehicle.Powertrain.CombustionEngine.ECT": 88.0,
    "Vehicle.OBD.ThrottlePosition": 35.0,
    "Vehicle.OBD.EngineLoad": 55.0,
    "Vehicle.Powertrain.FuelSystem.Level": 65.0,
    "Vehicle.OBD.ControlModuleVoltage": 14.1,
    "Vehicle.Powertrain.CombustionEngine.MAF": 25.0,
}


class TestAutoTwin:
    def test_initial_health_is_100(self):
        twin = AutoTwin("TEST-VIN")
        assert twin.overall_health() == 100.0
        for c in twin.components.values():
            assert c.score == 100.0
            assert c.status == "healthy"

    def test_normal_signals_maintain_health(self):
        twin = AutoTwin("TEST-VIN")
        for _ in range(10):
            twin.update(NORMAL_SIGNALS)
        # Health should remain high under normal signals
        assert twin.overall_health() >= 95.0

    def test_overheating_degrades_engine_and_cooling(self):
        twin = AutoTwin("TEST-VIN-HOT")
        hot_signals = dict(NORMAL_SIGNALS)
        hot_signals["Vehicle.Powertrain.CombustionEngine.ECT"] = 115.0

        for _ in range(20):
            twin.update(hot_signals)

        engine_score = twin.components["engine"].score
        cooling_score = twin.components["cooling"].score
        assert engine_score < 90.0, f"Engine should degrade: {engine_score}"
        assert cooling_score < 90.0, f"Cooling should degrade: {cooling_score}"

    def test_low_voltage_degrades_battery(self):
        twin = AutoTwin("TEST-VIN-BATT")
        low_v_signals = dict(NORMAL_SIGNALS)
        low_v_signals["Vehicle.OBD.ControlModuleVoltage"] = 11.5

        for _ in range(15):
            twin.update(low_v_signals)

        batt_score = twin.components["battery_12v"].score
        assert batt_score < 70.0, f"Battery should be critical: {batt_score}"
        assert twin.components["battery_12v"].status in ("warning", "critical")

    def test_hard_braking_degrades_brakes(self):
        twin = AutoTwin("TEST-VIN-BRAKE")
        # First update sets _prev_speed
        initial = dict(NORMAL_SIGNALS)
        initial["Vehicle.Speed"] = 100.0
        twin.update(initial)

        # Hard brake event: 100 → 30 km/h
        brake_signals = dict(NORMAL_SIGNALS)
        brake_signals["Vehicle.Speed"] = 30.0
        for _ in range(10):
            twin.update(brake_signals)

        brake_score = twin.components["brakes"].score
        assert brake_score < 99.0, f"Brakes should have degraded: {brake_score}"
