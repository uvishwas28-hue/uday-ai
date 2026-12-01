import json
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """Tracks active WebSocket connections and provides send/broadcast helpers."""

    def __init__(self) -> None:
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_event(self, websocket: WebSocket, event_type: str, payload: dict[str, Any] | None = None) -> None:
        message = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **(payload or {}),
        }
        await websocket.send_text(json.dumps(message, default=str))

    async def broadcast(self, event_type: str, payload: dict[str, Any] | None = None) -> None:
        for connection in list(self.active_connections):
            try:
                await self.send_event(connection, event_type, payload)
            except Exception:
                self.disconnect(connection)
