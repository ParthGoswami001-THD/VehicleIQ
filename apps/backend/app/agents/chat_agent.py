"""Gemini conversational chat agent for vehicle health Q&A.

No response caching — each conversation is unique.
Context includes current twin state and vehicle details.
"""
from __future__ import annotations

import google.generativeai as genai
import structlog

from app.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()

genai.configure(api_key=settings.gemini_api_key)

_SYSTEM_TEMPLATE = (
    "You are VehicleIQ, an expert automotive diagnostic AI assistant. "
    "You have access to real-time vehicle telemetry data for the vehicle below. "
    "Answer questions clearly, accurately, and helpfully. "
    "Do not hallucinate data — only refer to the vehicle state provided.\n\n"
    "Vehicle VIN: {vin}\n"
    "Overall health score: {health_score}/100\n"
    "Component health:\n{components}"
)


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

    system_instruction = _SYSTEM_TEMPLATE.format(
        vin=vin,
        health_score=health_score,
        components=components,
    )

    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=system_instruction,
    )

    # Build Gemini chat history format
    gemini_history = []
    for role, content in history[-10:]:  # last 10 turns max
        gemini_role = "user" if role == "user" else "model"
        gemini_history.append({"role": gemini_role, "parts": [content]})

    chat = model.start_chat(history=gemini_history)
    response = await chat.send_message_async(message)

    reply = response.text.strip()
    logger.info("chat_response_generated", vin=vin, message_length=len(message))
    return reply
