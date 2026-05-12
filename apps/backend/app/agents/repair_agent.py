"""Gemini repair recommendation agent.

Returns structured JSON: description, urgency, steps, cost estimate.
Redis cache: 300s TTL keyed by (fault_type, component, severity).
"""
from __future__ import annotations

import hashlib
import json

import google.generativeai as genai
import structlog

from app.config import get_settings
from app.redis_client import get_redis

logger = structlog.get_logger(__name__)
settings = get_settings()

genai.configure(api_key=settings.gemini_api_key)
_model = genai.GenerativeModel(
    model_name=settings.gemini_model,
    system_instruction=(
        "You are VehicleIQ repair AI. Return ONLY valid JSON with this exact schema:\n"
        '{"description": "one sentence describing the fault", '
        '"urgency": "immediate|soon|scheduled", '
        '"steps": ["step 1", "step 2", "step 3"], '
        '"estimated_cost_range": "€X–€Y or null"}\n'
        "No extra text, no markdown, just JSON."
    ),
)

_CACHE_TTL = 300  # 5 minutes


def _cache_key(fault_type: str, component: str, severity: str) -> str:
    raw = f"{fault_type}:{component}:{severity}"
    return f"gemini:repair:{hashlib.md5(raw.encode()).hexdigest()}"


async def generate_repair_recommendation(
    fault_type: str,
    component: str,
    severity: str,
    vehicle_oem: str | None = None,
    vehicle_model: str | None = None,
) -> dict:
    redis = await get_redis()
    key = _cache_key(fault_type, component, severity)

    cached = await redis.get(key)
    if cached:
        return json.loads(cached)

    vehicle_info = f"{vehicle_oem} {vehicle_model}" if vehicle_oem and vehicle_model else "unknown vehicle"
    prompt = (
        f"Vehicle: {vehicle_info}\n"
        f"Fault type: {fault_type}\n"
        f"Component: {component}\n"
        f"Severity: {severity}\n"
        "Provide repair recommendation as JSON."
    )

    response = await _model.generate_content_async(prompt)
    raw = response.text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        result = {
            "description": f"Fault detected in {component}: {fault_type}",
            "urgency": "soon",
            "steps": ["Inspect component", "Consult a qualified mechanic"],
            "estimated_cost_range": None,
        }

    await redis.setex(key, _CACHE_TTL, json.dumps(result))
    logger.info("repair_recommendation_generated", fault_type=fault_type, component=component)
    return result
