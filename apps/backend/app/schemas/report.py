from __future__ import annotations

from pydantic import BaseModel


class HealthReportSchema(BaseModel):
    vin: str
    health_score: float
    summary: str
    generated_at: str
    cached: bool = False


class RepairRecommendation(BaseModel):
    component: str
    description: str
    urgency: str
    steps: list[str]
    estimated_cost_range: str | None


class PdfReportResponse(BaseModel):
    vin: str
    task_id: str
    download_url: str | None = None
    status: str  # pending | ready | failed


class ChatMessage(BaseModel):
    role: str  # user | assistant
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


class ChatResponse(BaseModel):
    response: str
    vin: str
