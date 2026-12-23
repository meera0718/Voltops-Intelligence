"""Tenant-isolated WebSocket connection manager for VoltOps Intelligence."""
from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class OrganizationConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, organization_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[organization_id].add(websocket)

    def disconnect(self, organization_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(organization_id)
        if conns:
            conns.discard(websocket)

    async def broadcast_org(self, organization_id: str, event_type: str, payload: dict[str, Any]) -> None:
        conns = list(self._connections.get(organization_id, set()))
        if not conns:
            return
        message = json.dumps(
            {
                "event_type": event_type,
                "organization_id": organization_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "payload": payload,
            }
        )
        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(organization_id, ws)

    def broadcast_sync(self, organization_id: str, event_type: str, payload: dict[str, Any]) -> None:
        """Fire-and-forget helper usable from synchronous FastAPI handlers."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast_org(organization_id, event_type, payload))
        except RuntimeError:
            pass


ws_manager = OrganizationConnectionManager()
