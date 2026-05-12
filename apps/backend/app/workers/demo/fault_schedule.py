"""Deterministic 60-minute fault injection schedule for the demo fleet.

Faults are triggered by elapsed_seconds since demo service start.
The schedule is repeatable: reset the service to replay from the beginning.

Time reference:
  Tick 0 = service start
  Each Celery beat tick = 10 seconds
  Minute 5  = tick 30
  Minute 12 = tick 72
  Minute 20 = tick 120
  Minute 28 = tick 168
  Minute 35 = tick 210
  Minute 50 = tick 300  (recovery)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class FaultPatch:
    """Signal overrides applied during the active fault window."""
    signal_overrides: dict[str, float]
    duration_ticks: int  # how many ticks the fault persists


# Tick → {vin: FaultPatch}
FAULT_SCHEDULE: dict[int, dict[str, FaultPatch]] = {
    # ── Minute 5: Mercedes EQS — coolant overheating ─────────────────────────
    30: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 98.0,
            },
            duration_ticks=3,
        )
    },
    33: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 105.0,
            },
            duration_ticks=3,
        )
    },
    36: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 112.0,
            },
            duration_ticks=6,
        )
    },
    42: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 118.0,
            },
            duration_ticks=12,
        )
    },

    # ── Minute 12: VW ID.4 — battery drain ───────────────────────────────────
    72: {
        "VIN-VW-002": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ControlModuleVoltage": 12.8,
            },
            duration_ticks=3,
        )
    },
    75: {
        "VIN-VW-002": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ControlModuleVoltage": 12.2,
            },
            duration_ticks=3,
        )
    },
    78: {
        "VIN-VW-002": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ControlModuleVoltage": 11.8,
            },
            duration_ticks=6,
        )
    },
    84: {
        "VIN-VW-002": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ControlModuleVoltage": 11.2,
            },
            duration_ticks=15,
        )
    },

    # ── Minute 20: BMW iX — RPM spike at idle ─────────────────────────────────
    120: {
        "VIN-BMW-001": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.Speed": 4800.0,
                "Vehicle.Speed": 0.0,
            },
            duration_ticks=3,
        )
    },
    123: {
        "VIN-BMW-001": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.Speed": 5800.0,
                "Vehicle.Speed": 0.0,
            },
            duration_ticks=3,
        )
    },

    # ── Minute 28: Hyundai IONIQ — throttle variance ─────────────────────────
    168: {
        "VIN-HY-005": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ThrottlePosition": 95.0,
            },
            duration_ticks=2,
        )
    },
    170: {
        "VIN-HY-005": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ThrottlePosition": 5.0,
            },
            duration_ticks=2,
        )
    },
    172: {
        "VIN-HY-005": FaultPatch(
            signal_overrides={
                "Vehicle.OBD.ThrottlePosition": 90.0,
            },
            duration_ticks=2,
        )
    },

    # ── Minute 35: GM Silverado — electrical dropout ──────────────────────────
    210: {
        "VIN-GM-008": FaultPatch(
            signal_overrides={"Vehicle.OBD.ControlModuleVoltage": 11.5},
            duration_ticks=1,
        )
    },
    213: {
        "VIN-GM-008": FaultPatch(
            signal_overrides={"Vehicle.OBD.ControlModuleVoltage": 11.3},
            duration_ticks=1,
        )
    },
    216: {
        "VIN-GM-008": FaultPatch(
            signal_overrides={"Vehicle.OBD.ControlModuleVoltage": 11.0},
            duration_ticks=2,
        )
    },
    219: {
        "VIN-GM-008": FaultPatch(
            signal_overrides={"Vehicle.OBD.ControlModuleVoltage": 10.8},
            duration_ticks=1,
        )
    },
    222: {
        "VIN-GM-008": FaultPatch(
            signal_overrides={"Vehicle.OBD.ControlModuleVoltage": 11.1},
            duration_ticks=2,
        )
    },

    # ── Minute 50: Mercedes EQS — recovery ───────────────────────────────────
    300: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 95.0,
            },
            duration_ticks=3,
        )
    },
    303: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 90.0,
            },
            duration_ticks=3,
        )
    },
    306: {
        "VIN-MB-006": FaultPatch(
            signal_overrides={
                "Vehicle.Powertrain.CombustionEngine.ECT": 89.0,
            },
            duration_ticks=60,  # stays recovered
        )
    },
}

# Active faults: vin → (patch, expires_at_tick)
_active_faults: dict[str, tuple[FaultPatch, int]] = {}


def apply_fault_schedule(tick: int, vin: str, signals: dict[str, float]) -> dict[str, float]:
    """Mutate and return signals with any active fault patches applied."""
    # Activate new faults at this tick
    if tick in FAULT_SCHEDULE:
        for fault_vin, patch in FAULT_SCHEDULE[tick].items():
            _active_faults[fault_vin] = (patch, tick + patch.duration_ticks)

    # Expire old faults
    expired = [v for v, (_, exp) in _active_faults.items() if tick >= exp]
    for v in expired:
        del _active_faults[v]

    # Apply active fault overrides for this vehicle
    if vin in _active_faults:
        patch, _ = _active_faults[vin]
        signals.update(patch.signal_overrides)

    return signals
