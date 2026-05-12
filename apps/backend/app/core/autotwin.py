"""AutoTwin — digital twin component health scoring.

Maintains an independent 0–100 health score for each of 8 vehicle components.
Health degrades based on physics rules applied to incoming VSS signals.
Health recovers slowly when signals return to normal.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class ComponentHealth:
    name: str
    score: float = 100.0  # 0–100
    status: str = "healthy"  # healthy | advisory | warning | critical

    def update(self, delta: float) -> None:
        self.score = max(0.0, min(100.0, self.score + delta))
        if self.score >= 85:
            self.status = "healthy"
        elif self.score >= 65:
            self.status = "advisory"
        elif self.score >= 40:
            self.status = "warning"
        else:
            self.status = "critical"

    def to_dict(self) -> dict:
        return {"name": self.name, "health_score": round(self.score, 1), "status": self.status}


class AutoTwin:
    """Per-vehicle digital twin.

    Call update(signals) on every new signal batch.
    Read component_scores() to get the current twin state dict.
    """

    def __init__(self, vin: str) -> None:
        self.vin = vin
        self.components: dict[str, ComponentHealth] = {
            "engine": ComponentHealth("Engine"),
            "battery_12v": ComponentHealth("12V Battery"),
            "cooling": ComponentHealth("Cooling System"),
            "fuel": ComponentHealth("Fuel System"),
            "transmission": ComponentHealth("Transmission"),
            "brakes": ComponentHealth("Brakes"),
            "exhaust": ComponentHealth("Exhaust / Emissions"),
            "electrical": ComponentHealth("Electrical System"),
        }
        self._prev_speed: float | None = None

    def update(self, signals: dict[str, float]) -> None:
        ect = signals.get("Vehicle.Powertrain.CombustionEngine.ECT")
        rpm = signals.get("Vehicle.Powertrain.CombustionEngine.Speed")
        load = signals.get("Vehicle.OBD.EngineLoad")
        voltage = signals.get("Vehicle.OBD.ControlModuleVoltage")
        throttle = signals.get("Vehicle.OBD.ThrottlePosition")
        fuel = signals.get("Vehicle.Powertrain.FuelSystem.Level")
        speed = signals.get("Vehicle.Speed")

        self._update_engine(ect, rpm, load)
        self._update_battery(voltage)
        self._update_cooling(ect)
        self._update_fuel(fuel, throttle, load)
        self._update_transmission(speed, rpm)
        self._update_brakes(speed)
        self._update_exhaust(load, ect)
        self._update_electrical(voltage)

        self._prev_speed = speed

    # ── Component update rules ────────────────────────────────────────────────

    def _update_engine(self, ect: float | None, rpm: float | None, load: float | None) -> None:
        c = self.components["engine"]
        delta = 0.1  # slow natural recovery
        if ect is not None and ect > 105:
            delta -= 2.0 * min(1.0, (ect - 105) / 15)
        if rpm is not None and rpm > 5500:
            delta -= 1.0 * min(1.0, (rpm - 5500) / 1000)
        if load is not None and load > 95:
            delta -= 0.5
        c.update(delta)

    def _update_battery(self, voltage: float | None) -> None:
        c = self.components["battery_12v"]
        delta = 0.05
        if voltage is not None:
            if voltage < 12.5:
                delta -= 3.0
            elif voltage < 12.8:
                delta -= 1.0
            elif voltage < 13.5:
                delta -= 0.3
        c.update(delta)

    def _update_cooling(self, ect: float | None) -> None:
        c = self.components["cooling"]
        delta = 0.1
        if ect is not None:
            if ect > 105:
                delta -= 3.0 * min(1.0, (ect - 105) / 15)
            elif ect < 70:
                # Thermostat likely stuck — penalise
                delta -= 1.0
        c.update(delta)

    def _update_fuel(self, fuel: float | None, throttle: float | None, load: float | None) -> None:
        c = self.components["fuel"]
        delta = 0.05
        if fuel is not None and fuel < 10:
            delta -= 2.0
        c.update(delta)

    def _update_transmission(self, speed: float | None, rpm: float | None) -> None:
        c = self.components["transmission"]
        delta = 0.05
        if speed is not None and rpm is not None and rpm > 0 and speed > 5:
            # Abnormal gear ratio: speed/rpm should be roughly stable per vehicle
            gear_ratio = speed / rpm
            # Flag very high or very low ratios as potential faults
            if gear_ratio > 0.06 or gear_ratio < 0.002:
                delta -= 0.5
        c.update(delta)

    def _update_brakes(self, speed: float | None) -> None:
        c = self.components["brakes"]
        delta = 0.05
        if speed is not None and self._prev_speed is not None:
            deceleration = self._prev_speed - speed
            if deceleration > 25:  # >25 km/h drop in one cycle = hard brake
                delta -= 1.5
        c.update(delta)

    def _update_exhaust(self, load: float | None, ect: float | None) -> None:
        c = self.components["exhaust"]
        delta = 0.05
        if load is not None and load > 90:
            delta -= 0.3
        if ect is not None and ect > 105:
            delta -= 0.5
        c.update(delta)

    def _update_electrical(self, voltage: float | None) -> None:
        c = self.components["electrical"]
        delta = 0.05
        if voltage is not None and voltage < 12.5:
            delta -= 2.0
        c.update(delta)

    # ── Output ────────────────────────────────────────────────────────────────

    def component_scores(self) -> dict[str, dict]:
        return {k: v.to_dict() for k, v in self.components.items()}

    def overall_health(self) -> float:
        scores = [c.score for c in self.components.values()]
        return round(sum(scores) / len(scores), 1)


# ── Per-vehicle twin registry ─────────────────────────────────────────────────
import threading

_twins: dict[str, AutoTwin] = {}
_twin_lock = threading.Lock()


def get_twin(vin: str) -> AutoTwin:
    with _twin_lock:
        if vin not in _twins:
            _twins[vin] = AutoTwin(vin)
        return _twins[vin]
