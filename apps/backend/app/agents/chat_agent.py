"""Claude conversational chat agent for vehicle health Q&A.

Streaming response. No response caching — each conversation is unique.
Context includes current twin state and vehicle details.
"""
from __future__ import annotations

import anthropic
import structlog

from app.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()
_client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

_SYSTEM_TEMPLATE = """You are VehicleIQ, an expert automotive diagnostic AI assistant.
You have access to real-time vehicle telemetry data for the vehicle below.
Answer questions clearly, accurately, and helpfully.
Do not hallucinate data — only refer to the vehicle state provided.

Vehicle VIN: {vin}
Overall health score: {health_score}/100
Component health:
{components}
"""


async def generate_chat_response(
    vin: str,
    twin_state: dict,
    message: str,
    history: list[tuple[str, str]],
) -> str:
    health_score = twin_state.get("_overall_health", 100.0)
    components = "\n".join(
        f"  - {v['name']}: {v['health_score']:.0f}/100 ({v['status']})"
        for v in twin_state.values()
        if isinstance(v, dict) and "name" in v
    ) or "  No component data available"

    system = _SYSTEM_TEMPLATE.format(
        vin=vin,
        health_score=health_score,
        components=components,
    )

    messages = []
    for role, content in history[-10:]:  # last 10 turns max
        messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})

    response = await _client.messages.create(
        model=settings.anthropic_model,
        max_tokens=800,
        system=system,
        messages=messages,
    )

    reply = response.content[0].text.strip()
    logger.info("chat_response_generated", vin=vin, message_length=len(message))
    return reply
