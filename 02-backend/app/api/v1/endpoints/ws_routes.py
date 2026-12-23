"""Authenticated tenant-isolated WebSocket endpoints (/api/v1/ws/*)."""
from __future__ import annotations

import jwt
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.security import decode_access_token
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Real-Time WebSocket"])


@router.websocket("/ws/organizations/{organization_id}")
async def organization_websocket(
    websocket: WebSocket,
    organization_id: str,
    token: str | None = Query(default=None),
) -> None:
    if not token:
        await websocket.close(code=4401, reason="Authentication token query param required")
        return
    try:
        payload = decode_access_token(token)
        token_org = payload.get("org_id")
    except jwt.InvalidTokenError:
        await websocket.close(code=4401, reason="Invalid or expired token")
        return

    if token_org != organization_id:
        await websocket.close(code=4403, reason="Organization access denied")
        return

    await ws_manager.connect(organization_id, websocket)
    await websocket.send_json(
        {
            "event_type": "connection_status",
            "organization_id": organization_id,
            "payload": {
                "connected": True,
                "live_device_telemetry": "DATA_UNAVAILABLE",
                "message": "Authenticated channel open for optimization, tariff, and dispatch events. No physical OCPP/telematics devices connected.",
            },
        }
    )
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"event_type": "pong", "organization_id": organization_id})
    except WebSocketDisconnect:
        ws_manager.disconnect(organization_id, websocket)
