"""Gemini health report agent.

Generates a 4-sentence plain-English vehicle health summary.
Redis cache: 60s TTL keyed by (vin, health_score_bucket).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

import google.generativeai as genai
import structlog

from app.config import get_settings
from app.redis_client import get_redis
from app.schemas.report import HealthReportSchema

logger = structlog.get_logger(__name__)
settings = get_settings()

genai.configure(api_key=settings.gemini_api_key)
_model = genai.GenerativeModel(
    model_name=settings.gemini_model,
    system_instruction=(
        "You are VehicleIQ, an expert automotive diagnostic AI. "
        "Respond ONLY with a 4-sentence plain-English health summary for a vehicle. "
        "Do not use bullet points, headers, or technical jargon. "
        "Be direct, clear, and actionable. Mention the most critical issue first if any exist."
    ),
)

_CACHE_TTL = 60  # seconds


def _cache_key(vin: str, health_score: float, anomaly_count: int) -> str:
    bucket = int(health_score / 5) * 5  # bucket to nearest 5 for better cache hits
    raw = f"{vin}:{bucket}:{anomaly_count}"
    return f"gemini:health:{hashlib.md5(raw.encode()).hexdigest()}"


async def generate_health_report(
    vin: str,
    health_score: float,
    anomaly_count: int = 0,
    twin_state: dict | None = None,
) -> HealthReportSchema:
    redis = await get_redis()
    key = _cache_key(vin, health_score, anomaly_count)

    cached = await redis.get(key)
    if cached:
        data = json.loads(cached)
        return HealthReportSchema(**data, cached=True)

    status = (
        "excellent" if health_score >= 85
        else "good" if health_score >= 65
        else "degraded" if health_score >= 40
        else "critical"
    )
    prompt = (
        f"Vehicle VIN: {vin}\n"
        f"Overall health score: {health_score:.1f}/100 ({status})\n"
        f"Open anomalies: {anomaly_count}\n"
    )
    if twin_state:
        components_str = ", ".join(
            f"{v['name']}: {v['health_score']:.0f}"
            for v in twin_state.values()
            if isinstance(v, dict)
        )
        prompt += f"Component health: {components_str}\n"
    prompt += "\nProvide a 4-sentence health summary."

    response = await _model.generate_content_async(prompt)
    summary = response.text.strip()

    result = HealthReportSchema(
        vin=vin,
        health_score=health_score,
        summary=summary,
        generated_at=datetime.now(timezone.utc).isoformat(),
        cached=False,
    )
    await redis.setex(key, _CACHE_TTL, result.model_dump_json())
    logger.info("health_report_generated", vin=vin, health_score=health_score)
    return result
