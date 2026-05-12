"""Signal generators for the 8 demo vehicles.

Each generator returns a dict of {vss_path: float_value} that mimics realistic
OBD-II telemetry. Values are randomised within realistic ranges and then
modulated by the active fault schedule.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


@dataclass
class DemoVehicle:
    vin: str
    oem: str
    model: str
    year: int
    baseline_health: float

    # Baseline signal ranges: {vss_path: (min, max)}
    signal_ranges: dict[str, tuple[float, float]] = field(default_factory=dict)

    def generate_normal(self, tick: int) -> dict[str, float]:
        """Generate a normal (no-fault) signal snapshot with slight variation."""
        signals = {}
        for path, (lo, hi) in self.signal_ranges.items():
            base = (lo + hi) / 2
            noise = random.gauss(0, (hi - lo) * 0.05)
            # Add a slow sinusoidal drift to simulate real driving patterns
            drift = math.sin(tick * 0.1) * (hi - lo) * 0.1
            value = base + noise + drift
            value = max(lo, min(hi, value))
            signals[path] = round(value, 3)
        return signals


# ── 8 Demo vehicle definitions ────────────────────────────────────────────────

_COMMON_RANGES: dict[str, tuple[float, float]] = {
    "Vehicle.Speed": (0.0, 120.0),
    "Vehicle.Powertrain.CombustionEngine.Speed": (800.0, 3500.0),
    "Vehicle.Powertrain.CombustionEngine.ECT": (82.0, 95.0),
    "Vehicle.OBD.ThrottlePosition": (10.0, 60.0),
    "Vehicle.OBD.EngineLoad": (20.0, 70.0),
    "Vehicle.Powertrain.FuelSystem.Level": (40.0, 85.0),
    "Vehicle.OBD.ControlModuleVoltage": (13.8, 14.4),
    "Vehicle.Powertrain.CombustionEngine.MAF": (20.0, 30.0),
}

DEMO_VEHICLES: dict[str, DemoVehicle] = {
    "VIN-BMW-001": DemoVehicle(
        vin="VIN-BMW-001", oem="BMW", model="iX xDrive50", year=2023,
        baseline_health=87.0,
        signal_ranges={**_COMMON_RANGES},
    ),
    "VIN-VW-002": DemoVehicle(
        vin="VIN-VW-002", oem="Volkswagen", model="ID.4 GTX", year=2023,
        baseline_health=64.0,
        signal_ranges={
            **_COMMON_RANGES,
            "Vehicle.OBD.ControlModuleVoltage": (13.5, 14.2),
        },
    ),
    "VIN-TY-003": DemoVehicle(
        vin="VIN-TY-003", oem="Toyota", model="Camry Hybrid", year=2022,
        baseline_health=91.0,
        signal_ranges={
            **_COMMON_RANGES,
            "Vehicle.Powertrain.CombustionEngine.ECT": (80.0, 92.0),
            "Vehicle.OBD.EngineLoad": (15.0, 55.0),
        },
    ),
    "VIN-FD-004": DemoVehicle(
        vin="VIN-FD-004", oem="Ford", model="F-150 Lightning", year=2024,
        baseline_health=95.0,
        signal_ranges={
            **_COMMON_RANGES,
            "Vehicle.OBD.ControlModuleVoltage": (14.0, 14.5),
        },
    ),
    "VIN-HY-005": DemoVehicle(
        vin="VIN-HY-005", oem="Hyundai", model="IONIQ 6", year=2023,
        baseline_health=83.0,
        signal_ranges={**_COMMON_RANGES},
    ),
    "VIN-MB-006": DemoVehicle(
        vin="VIN-MB-006", oem="Mercedes-Benz", model="EQS 450+", year=2022,
        baseline_health=42.0,
        signal_ranges={
            **_COMMON_RANGES,
            "Vehicle.Powertrain.CombustionEngine.ECT": (88.0, 95.0),
        },
    ),
    "VIN-RV-007": DemoVehicle(
        vin="VIN-RV-007", oem="Rivian", model="R1T", year=2024,
        baseline_health=97.0,
        signal_ranges={
            **_COMMON_RANGES,
            "Vehicle.OBD.ControlModuleVoltage": (14.0, 14.6),
            "Vehicle.Powertrain.CombustionEngine.ECT": (78.0, 90.0),
        },
    ),
    "VIN-GM-008": DemoVehicle(
        vin="VIN-GM-008", oem="GMC", model="Silverado EV", year=2024,
        baseline_health=71.0,
        signal_ranges={
            **_COMMON_RANGES,
            "Vehicle.OBD.ControlModuleVoltage": (13.2, 14.3),
        },
    ),
}
