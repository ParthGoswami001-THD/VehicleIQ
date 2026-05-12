"""Integration tests for POST /api/v1/telemetry."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import DEMO_VIN


@pytest.mark.asyncio
class TestTelemetryIngest:
    VALID_PAYLOAD = {
        "vin": DEMO_VIN,
        "signals": [
            {
                "path": "Vehicle.Speed",
                "value": 80.0,
                "unit": "km/h",
            },
            {
                "path": "Vehicle.Powertrain.CombustionEngine.ECT",
                "value": 90.0,
                "unit": "degC",
            },
            {
                "path": "Vehicle.OBD.ControlModuleVoltage",
                "value": 14.0,
                "unit": "V",
            },
        ],
    }

    @pytest.fixture(autouse=True)
    def mock_auth(self):
        from app.middleware.auth import AuthenticatedUser
        mock_user = AuthenticatedUser(
            uid="test-uid",
            email="test@example.com",
            tenant_id="00000000-0000-0000-0000-000000000001",
            role="admin",
        )
        with patch("app.api.v1.routes.telemetry.get_current_user", return_value=mock_user):
            yield

    @pytest.fixture(autouse=True)
    def mock_celery(self):
        with patch("app.api.v1.routes.telemetry.celery_app") as mock:
            mock.send_task.return_value = MagicMock(id="test-task-id")
            yield mock

    async def test_valid_payload_returns_200(self, client):
        resp = await client.post("/api/v1/telemetry", json=self.VALID_PAYLOAD)
        assert resp.status_code == 200
        data = resp.json()
        assert data["vin"] == DEMO_VIN
        assert data["signals_accepted"] == 3
        assert "health_score" in data

    async def test_invalid_vin_too_short(self, client):
        payload = {**self.VALID_PAYLOAD, "vin": "SHORT"}
        resp = await client.post("/api/v1/telemetry", json=payload)
        assert resp.status_code == 422

    async def test_invalid_vss_path_rejected(self, client):
        payload = {
            **self.VALID_PAYLOAD,
            "signals": [{"path": "NotAVssPath", "value": 1.0}],
        }
        resp = await client.post("/api/v1/telemetry", json=payload)
        assert resp.status_code == 422

    async def test_empty_signals_rejected(self, client):
        payload = {**self.VALID_PAYLOAD, "signals": []}
        resp = await client.post("/api/v1/telemetry", json=payload)
        assert resp.status_code == 422

    async def test_celery_task_queued(self, client, mock_celery):
        await client.post("/api/v1/telemetry", json=self.VALID_PAYLOAD)
        mock_celery.send_task.assert_called_once_with(
            "workers.anomaly_worker.run_anomaly_detection",
            kwargs={"vin": DEMO_VIN, "signal_count": 3},
            priority=5,
        )
