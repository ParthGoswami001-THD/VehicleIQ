from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import NotFoundError
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.models.vehicle import Vehicle
from app.schemas.report import ChatRequest, ChatResponse, HealthReportSchema, PdfReportResponse
from app.workers.celery_app import celery_app

router = APIRouter()


@router.get("/{vin}", response_model=HealthReportSchema)
async def get_health_report(
    vin: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> HealthReportSchema:
    """Generate (or return cached) Claude AI health report for a vehicle."""
    from app.agents.health_agent import generate_health_report
    result = await db.execute(select(Vehicle).where(Vehicle.vin == vin.upper()))
    vehicle = result.scalar_one_or_none()
    if vehicle is None:
        raise NotFoundError(f"Vehicle {vin} not found")

    report = await generate_health_report(vin=vehicle.vin, health_score=vehicle.health_score)
    return report


@router.post("/{vin}/pdf", response_model=PdfReportResponse)
async def request_pdf_report(
    vin: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PdfReportResponse:
    """Queue PDF generation; returns task_id. Poll or use download_url once ready."""
    result = await db.execute(select(Vehicle).where(Vehicle.vin == vin.upper()))
    if result.scalar_one_or_none() is None:
        raise NotFoundError(f"Vehicle {vin} not found")

    task = celery_app.send_task(
        "workers.pdf_worker.generate_pdf_report",
        kwargs={"vin": vin.upper()},
    )
    return PdfReportResponse(vin=vin.upper(), task_id=task.id, status="pending")


@router.post("/{vin}/chat", response_model=ChatResponse)
async def vehicle_chat(
    vin: str,
    body: ChatRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """Conversational Claude chat about a specific vehicle's health."""
    from app.agents.chat_agent import generate_chat_response
    result = await db.execute(select(Vehicle).where(Vehicle.vin == vin.upper()))
    vehicle = result.scalar_one_or_none()
    if vehicle is None:
        raise NotFoundError(f"Vehicle {vin} not found")

    response = await generate_chat_response(
        vin=vehicle.vin,
        twin_state=vehicle.twin_state or {},
        message=body.message,
        history=[(m.role, m.content) for m in body.history],
    )
    return ChatResponse(response=response, vin=vehicle.vin)
