"""WebSocket endpoints.

/ws/fleet       — broadcasts fleet-wide health score + anomaly events
/ws/vehicle/{vin} — broadcasts events for a single vehicle

Auth: Firebase JWT passed as ?token=<jwt> query parameter on connect.
Anomaly broadcast latency target: < 500ms from anomaly_worker detection.
"""
from __future__ import annotations

import structlog
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.websocket.manager import ws_manager

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.websocket("/fleet")
async def fleet_websocket(
    websocket: WebSocket,
    token: str = Query(..., description="Firebase JWT"),
) -> None:
    client_id = await ws_manager.connect(websocket, room="fleet", token=token)
    if client_id is None:
        return  # Auth rejected — manager already closed the connection

    try:
        while True:
            # Keep-alive: discard any client pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(client_id, room="fleet")
        logger.info("ws_fleet_disconnect", client_id=client_id)


@router.websocket("/vehicle/{vin}")
async def vehicle_websocket(
    vin: str,
    websocket: WebSocket,
    token: str = Query(..., description="Firebase JWT"),
) -> None:
    room = f"vehicle:{vin.upper()}"
    client_id = await ws_manager.connect(websocket, room=room, token=token)
    if client_id is None:
        return

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(client_id, room=room)
        logger.info("ws_vehicle_disconnect", client_id=client_id, vin=vin)
