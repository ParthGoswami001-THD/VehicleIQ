"""Integration tests for the /api/health endpoint."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health_returns_200(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            with (
                patch("app.main.get_redis", return_value=AsyncMock(ping=AsyncMock(return_value=True))),
                patch("app.main.AsyncSessionFactory"),
                patch("app.main.celery_app"),
            ):
                resp = await client.get("/api/health")
        assert resp.status_code == 200

    async def test_health_body_schema(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            with (
                patch("app.main.get_redis", return_value=AsyncMock(ping=AsyncMock(return_value=True))),
                patch("app.main.AsyncSessionFactory"),
                patch("app.main.celery_app"),
            ):
                resp = await client.get("/api/health")

        body = resp.json()
        assert "status"  in body
        assert "version" in body
        assert "env"     in body
        assert "checks"  in body
        assert "timestamp" in body

    async def test_health_no_auth_required(self):
        """Health endpoint must be accessible without a JWT."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            with (
                patch("app.main.get_redis", return_value=AsyncMock(ping=AsyncMock(return_value=True))),
                patch("app.main.AsyncSessionFactory"),
                patch("app.main.celery_app"),
            ):
                resp = await client.get("/api/health")
        # Must NOT return 401 or 403
        assert resp.status_code not in (401, 403)

    async def test_degraded_status_when_redis_down(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            with (
                patch("app.main.get_redis", side_effect=ConnectionError("Redis down")),
                patch("app.main.AsyncSessionFactory"),
                patch("app.main.celery_app"),
            ):
                resp = await client.get("/api/health")

        body = resp.json()
        assert body["status"] == "degraded"
        assert "error" in body["checks"]["redis"]
