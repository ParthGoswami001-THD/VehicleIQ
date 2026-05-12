"""Redis-backed WebSocket connection manager.

Supports two room types:
  - "fleet"         — receives all anomaly + health score events
  - "vehicle:{vin}" — receives events for a specific vehicle only

All active connections are registered in Redis so any Celery worker can
broadcast to them by publishing to a Redis pub/sub channel.

Broadcast latency target: < 500ms from anomaly detection.
"""
from __future__ import annotations

import asyncio
import json
import uuid

import structlog
from fastapi import WebSocket, WebSocketDisconnect, status

from app.redis_client import get_redis

logger = structlog.get_logger(__name__)

_WS_REGISTRY_KEY = "ws:connections"  # Redis hash: client_id → room
_PUBSUB_CHANNEL_PREFIX = "ws:broadcast:"  # channel per room

# Maximum seconds to wait for clean disconnect on server-initiated close
_CLOSE_TIMEOUT = 5.0


class ConnectionRegistry:
    """In-process WebSocket registry for this worker process."""

    def __init__(self) -> None:
        self._connections: dict[str, tuple[WebSocket, str]] = {}  # client_id → (ws, room)
        self._lock = asyncio.Lock()

    async def add(self, client_id: str, websocket: WebSocket, room: str) -> None:
        async with self._lock:
            self._connections[client_id] = (websocket, room)

    async def remove(self, client_id: str) -> None:
        async with self._lock:
            self._connections.pop(client_id, None)

    async def send_to_room(self, room: str, message: dict) -> None:
        payload = json.dumps(message)
        dead: list[str] = []
        async with self._lock:
            targets = [
                (cid, ws)
                for cid, (ws, r) in self._connections.items()
                if r == room or r == "fleet"  # fleet room receives everything
            ]
        for cid, ws in targets:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(cid)

        for cid in dead:
            await self.remove(cid)


class WebSocketManager:
    def __init__(self) -> None:
        self._registry = ConnectionRegistry()
        self._listener_task: asyncio.Task | None = None  # type: ignore[type-arg]

    async def connect(
        self,
        websocket: WebSocket,
        room: str,
        token: str,
    ) -> str | None:
        """Accept the connection after verifying the JWT. Returns client_id or None on auth failure."""
        from app.middleware.auth import _get_firebase_public_keys, _decode_token
        from jose import JWTError

        try:
            jwks = await _get_firebase_public_keys()
            _decode_token(token, jwks)
        except Exception:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return None

        await websocket.accept()
        client_id = str(uuid.uuid4())
        await self._registry.add(client_id, websocket, room)

        redis = await get_redis()
        await redis.hset(_WS_REGISTRY_KEY, client_id, room)

        # Ensure pub/sub listener is running
        if self._listener_task is None or self._listener_task.done():
            self._listener_task = asyncio.create_task(self._pubsub_listener())

        logger.info("ws_connected", client_id=client_id, room=room)
        return client_id

    async def disconnect(self, client_id: str, room: str) -> None:
        await self._registry.remove(client_id)
        redis = await get_redis()
        await redis.hdel(_WS_REGISTRY_KEY, client_id)
        logger.info("ws_disconnected", client_id=client_id, room=room)

    async def broadcast(self, room: str, message: dict) -> None:
        """Broadcast to all local connections AND publish to Redis for other workers."""
        await self._registry.send_to_room(room, message)

        # Also publish "fleet" events to the fleet channel
        redis = await get_redis()
        channel = f"{_PUBSUB_CHANNEL_PREFIX}{room}"
        await redis.publish(channel, json.dumps(message))
        if room != "fleet":
            await redis.publish(f"{_PUBSUB_CHANNEL_PREFIX}fleet", json.dumps(message))

    async def _pubsub_listener(self) -> None:
        """Listen for broadcasts from other worker processes via Redis pub/sub."""
        redis = await get_redis()
        pubsub = redis.pubsub()
        await pubsub.psubscribe(f"{_PUBSUB_CHANNEL_PREFIX}*")

        try:
            async for raw_message in pubsub.listen():
                if raw_message["type"] != "pmessage":
                    continue
                channel: str = raw_message["channel"]
                room = channel.removeprefix(_PUBSUB_CHANNEL_PREFIX)
                try:
                    data = json.loads(raw_message["data"])
                    await self._registry.send_to_room(room, data)
                except Exception as exc:
                    logger.warning("pubsub_dispatch_error", error=str(exc))
        except Exception as exc:
            logger.error("pubsub_listener_crashed", error=str(exc))


# Singleton — one per FastAPI worker process
ws_manager = WebSocketManager()


async def broadcast_anomaly(vin: str, anomaly_dict: dict) -> None:
    """Called by Celery anomaly worker after saving an anomaly."""
    event = {"type": "anomaly", "vin": vin, "data": anomaly_dict}
    await ws_manager.broadcast(f"vehicle:{vin}", event)


async def broadcast_health_update(vin: str, health_score: float, twin_state: dict) -> None:
    event = {
        "type": "health_update",
        "vin": vin,
        "data": {"health_score": health_score, "twin_state": twin_state},
    }
    await ws_manager.broadcast(f"vehicle:{vin}", event)
