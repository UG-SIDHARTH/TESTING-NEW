"""In-memory WebSocket connection registry for real-time social messaging."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class SocialWebSocketHub:
    """Tracks active WebSocket clients per authenticated user_id."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[user_id].add(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(user_id)
        if conns:
            conns.discard(websocket)
            if not conns:
                self._connections.pop(user_id, None)

    def is_online(self, user_id: str) -> bool:
        return bool(self._connections.get(user_id))

    async def send_to_users(self, user_ids: list[str], event: dict[str, Any]) -> list[str]:
        """Broadcast JSON frame to connected sockets for targets; return delivered IDs."""
        delivered: list[str] = []
        for uid in set(user_ids):
            conns = list(self._connections.get(uid, ()))
            if not conns:
                continue
            dead: list[WebSocket] = []
            sent_any = False
            for ws in conns:
                try:
                    await ws.send_json(event)
                    sent_any = True
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self.disconnect(uid, ws)
            if sent_any:
                delivered.append(uid)
        return delivered


ws_hub = SocialWebSocketHub()
