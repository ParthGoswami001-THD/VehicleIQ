"""PDF health report generation worker.

Generates a PDF using ReportLab, uploads to Cloudflare R2,
and returns a signed download URL.
"""
from __future__ import annotations

import asyncio
import io
from datetime import datetime, timezone

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


@celery_app.task(
    name="workers.pdf_worker.generate_pdf_report",
    bind=True,
    max_retries=2,
    queue="pdf",
)
def generate_pdf_report(self, vin: str) -> dict:  # type: ignore[no-untyped-def]
    try:
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(_build_and_upload_pdf(vin))
        loop.close()
        return result
    except Exception as exc:
        logger.error("pdf_worker_failed", vin=vin, error=str(exc))
        raise self.retry(exc=exc)


async def _build_and_upload_pdf(vin: str) -> dict:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib import colors
    import boto3
    from botocore.config import Config

    from app.config import get_settings
    from app.core.autotwin import get_twin
    from app.agents.health_agent import generate_health_report
    from app.database import get_db_context
    from app.models.vehicle import Vehicle
    from app.models.anomaly import Anomaly
    from sqlalchemy import select

    settings = get_settings()
    now = datetime.now(timezone.utc)

    async with get_db_context() as db:
        vehicle_result = await db.execute(select(Vehicle).where(Vehicle.vin == vin))
        vehicle = vehicle_result.scalar_one_or_none()

        anomaly_result = await db.execute(
            select(Anomaly)
            .where(Anomaly.vin == vin, Anomaly.resolved_at.is_(None))
            .order_by(Anomaly.detected_at.desc())
            .limit(10)
        )
        anomalies = anomaly_result.scalars().all()

    if vehicle is None:
        raise ValueError(f"Vehicle {vin} not found")

    report = await generate_health_report(
        vin=vin,
        health_score=vehicle.health_score,
        anomaly_count=len(anomalies),
        twin_state=vehicle.twin_state or {},
    )

    # Build PDF in memory
    buf = io.BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"VehicleIQ Health Report — {vin}")

    story = []
    story.append(Paragraph(f"VehicleIQ Health Report", styles["Title"]))
    story.append(Paragraph(f"VIN: {vin}", styles["Heading2"]))
    story.append(Paragraph(f"Generated: {now.strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Health Score: {vehicle.health_score:.1f}/100", styles["Heading2"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(report.summary, styles["Normal"]))
    story.append(Spacer(1, 12))

    if vehicle.twin_state:
        story.append(Paragraph("Component Health", styles["Heading2"]))
        table_data = [["Component", "Score", "Status"]]
        for comp in vehicle.twin_state.values():
            if isinstance(comp, dict) and "name" in comp:
                table_data.append([comp["name"], f"{comp['health_score']:.1f}", comp["status"]])
        t = Table(table_data, colWidths=[200, 80, 100])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
        ]))
        story.append(t)
        story.append(Spacer(1, 12))

    if anomalies:
        story.append(Paragraph("Open Anomalies", styles["Heading2"]))
        for a in anomalies:
            story.append(Paragraph(
                f"• [{a.severity.upper()}] {a.fault_type} — {a.path}",
                styles["Normal"],
            ))
            if a.claude_explanation:
                story.append(Paragraph(f"  {a.claude_explanation}", styles["Normal"]))
        story.append(Spacer(1, 6))

    doc.build(story)

    # Upload to Cloudflare R2
    pdf_bytes = buf.getvalue()
    object_key = f"reports/{vin}/{now.strftime('%Y%m%d_%H%M%S')}_health_report.pdf"

    s3_client = boto3.client(
        "s3",
        endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )
    s3_client.put_object(
        Bucket=settings.r2_bucket_name,
        Key=object_key,
        Body=pdf_bytes,
        ContentType="application/pdf",
    )
    download_url = s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.r2_bucket_name, "Key": object_key},
        ExpiresIn=3600,
    )

    logger.info("pdf_generated", vin=vin, key=object_key)
    return {"vin": vin, "download_url": download_url, "status": "ready"}
