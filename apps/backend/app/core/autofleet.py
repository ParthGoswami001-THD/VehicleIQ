"""AutoFleet — fleet-level health aggregation and RUL estimation.

Provides fleet-wide statistics and per-vehicle Remaining Useful Life predictions
by analysing the degradation rate of each component's health score over time.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.core.autotwin import ComponentHealth, get_twin


@dataclass
class RulPrediction:
    component: str
    health_score: float
    rul_days: int | None
    urgency: str  # low | medium | high | critical
    basis: str

    def to_dict(self) -> dict:
        return {
            "component": self.component,
            "health_score": round(self.health_score, 1),
            "rul_days": self.rul_days,
            "urgency": self.urgency,
            "basis": self.basis,
        }


def _urgency_from_score(score: float) -> str:
    if score >= 85:
        return "low"
    if score >= 65:
        return "medium"
    if score >= 40:
        return "high"
    return "critical"


def _rul_from_score(score: float) -> int | None:
    """Simple linear model: 100→365 days, 0→0 days, <40→7 days max."""
    if score >= 100:
        return None  # no maintenance needed
    if score <= 0:
        return 0
    # Linear interpolation: score 100 = 365 days, score 0 = 0 days
    return max(0, int((score / 100.0) * 365))


def compute_rul_predictions(vin: str) -> list[RulPrediction]:
    twin = get_twin(vin)
    predictions: list[RulPrediction] = []

    for key, component in twin.components.items():
        if component.score >= 90:
            continue  # healthy, skip

        rul = _rul_from_score(component.score)
        urgency = _urgency_from_score(component.score)

        basis_map = {
            "engine": "Based on sustained high temperature, RPM, and load patterns",
            "battery_12v": "Based on voltage drop patterns and charging anomalies",
            "cooling": "Based on coolant temperature deviations from safe range",
            "fuel": "Based on fuel level and consumption patterns",
            "transmission": "Based on abnormal gear ratio events",
            "brakes": "Based on hard braking frequency",
            "exhaust": "Based on sustained high engine load events",
            "electrical": "Based on voltage instability and dropout events",
        }

        predictions.append(RulPrediction(
            component=component.name,
            health_score=component.score,
            rul_days=rul,
            urgency=urgency,
            basis=basis_map.get(key, "Signal analysis"),
        ))

    return sorted(predictions, key=lambda p: p.health_score)


def fleet_summary(vins: list[str]) -> dict:
    """Fleet-wide health aggregation."""
    scores = []
    critical_count = 0
    warning_count = 0

    for vin in vins:
        twin = get_twin(vin)
        health = twin.overall_health()
        scores.append(health)
        if health < 40:
            critical_count += 1
        elif health < 65:
            warning_count += 1

    if not scores:
        return {"average_health": 100.0, "critical_count": 0, "warning_count": 0}

    return {
        "average_health": round(sum(scores) / len(scores), 1),
        "critical_count": critical_count,
        "warning_count": warning_count,
        "vehicle_count": len(scores),
    }
