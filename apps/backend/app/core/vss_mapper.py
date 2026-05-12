"""Maps OBD-II PID responses to COVESA VSS 3.0 signal paths and SI units.

OBD-II PID → VSS path + unit. Used by mobile apps and the demo data service.
"""
from __future__ import annotations

from dataclasses import dataclass

# ── OBD-II PID definitions ────────────────────────────────────────────────────

@dataclass(frozen=True)
class PidDefinition:
    pid: str           # hex PID code e.g. "010D"
    vss_path: str      # COVESA VSS 3.0 dot-path
    unit: str
    min_val: float
    max_val: float
    scale: float = 1.0  # multiply raw byte value by this
    offset: float = 0.0

OBD_PID_MAP: dict[str, PidDefinition] = {
    "010D": PidDefinition(
        pid="010D",
        vss_path="Vehicle.Speed",
        unit="km/h",
        min_val=0.0,
        max_val=255.0,
    ),
    "010C": PidDefinition(
        pid="010C",
        vss_path="Vehicle.Powertrain.CombustionEngine.Speed",
        unit="rpm",
        min_val=0.0,
        max_val=16383.75,
        scale=0.25,
    ),
    "0105": PidDefinition(
        pid="0105",
        vss_path="Vehicle.Powertrain.CombustionEngine.ECT",
        unit="degC",
        min_val=-40.0,
        max_val=215.0,
        offset=-40.0,
    ),
    "0111": PidDefinition(
        pid="0111",
        vss_path="Vehicle.OBD.ThrottlePosition",
        unit="percent",
        min_val=0.0,
        max_val=100.0,
        scale=100.0 / 255.0,
    ),
    "0104": PidDefinition(
        pid="0104",
        vss_path="Vehicle.OBD.EngineLoad",
        unit="percent",
        min_val=0.0,
        max_val=100.0,
        scale=100.0 / 255.0,
    ),
    "012F": PidDefinition(
        pid="012F",
        vss_path="Vehicle.Powertrain.FuelSystem.Level",
        unit="percent",
        min_val=0.0,
        max_val=100.0,
        scale=100.0 / 255.0,
    ),
    "0142": PidDefinition(
        pid="0142",
        vss_path="Vehicle.OBD.ControlModuleVoltage",
        unit="V",
        min_val=0.0,
        max_val=65.535,
        scale=1.0 / 1000.0,
    ),
    "010F": PidDefinition(
        pid="010F",
        vss_path="Vehicle.Powertrain.CombustionEngine.MAF",
        unit="degC",
        min_val=-40.0,
        max_val=215.0,
        offset=-40.0,
    ),
}

# All VSS paths we care about
ALL_VSS_PATHS: frozenset[str] = frozenset(d.vss_path for d in OBD_PID_MAP.values())

# ── Physics thresholds for severity determination ──────────────────────────────

@dataclass(frozen=True)
class PhysicsThreshold:
    path: str
    warning_low: float | None = None
    warning_high: float | None = None
    critical_low: float | None = None
    critical_high: float | None = None

PHYSICS_THRESHOLDS: list[PhysicsThreshold] = [
    PhysicsThreshold(
        path="Vehicle.Powertrain.CombustionEngine.ECT",
        warning_high=100.0,
        critical_high=105.0,
        warning_low=60.0,
        critical_low=None,
    ),
    PhysicsThreshold(
        path="Vehicle.OBD.ControlModuleVoltage",
        warning_low=12.8,
        critical_low=12.5,
        warning_high=None,
        critical_high=None,
    ),
    PhysicsThreshold(
        path="Vehicle.Powertrain.CombustionEngine.Speed",
        warning_high=5500.0,
        critical_high=6500.0,
    ),
    PhysicsThreshold(
        path="Vehicle.OBD.EngineLoad",
        warning_high=95.0,
        critical_high=100.0,
    ),
]

_THRESHOLD_MAP: dict[str, PhysicsThreshold] = {t.path: t for t in PHYSICS_THRESHOLDS}


def get_physics_severity(path: str, value: float) -> str:
    """Return 'normal' | 'advisory' | 'warning' | 'critical' based on physics thresholds."""
    thresh = _THRESHOLD_MAP.get(path)
    if thresh is None:
        return "normal"

    if thresh.critical_high is not None and value >= thresh.critical_high:
        return "critical"
    if thresh.critical_low is not None and value <= thresh.critical_low:
        return "critical"
    if thresh.warning_high is not None and value >= thresh.warning_high:
        return "warning"
    if thresh.warning_low is not None and value <= thresh.warning_low:
        return "warning"
    return "normal"


def pid_to_vss(pid: str, raw_byte_value: int) -> tuple[str, float, str] | None:
    """Convert a raw OBD-II PID byte value to (vss_path, float_value, unit)."""
    defn = OBD_PID_MAP.get(pid.upper())
    if defn is None:
        return None
    value = raw_byte_value * defn.scale + defn.offset
    value = max(defn.min_val, min(defn.max_val, value))
    return defn.vss_path, round(value, 4), defn.unit
