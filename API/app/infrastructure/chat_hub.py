from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ChatHub:
    def __init__(self) -> None:
        self._sockets: dict[str, set[tuple[WebSocket, str]]] = defaultdict(set)

    def connect(self, pair_id: str, websocket: WebSocket, role: str) -> None:
        self._sockets[pair_id].add((websocket, role))

    def disconnect(self, pair_id: str, websocket: WebSocket, role: str) -> None:
        sockets = self._sockets.get(pair_id)
        if sockets is not None:
            sockets.discard((websocket, role))
            if not sockets:
                self._sockets.pop(pair_id, None)

    async def publish(self, event: dict[str, Any]) -> None:
        for websocket, role in list(self._sockets.get(event["pairId"], ())):
            payload = event
            if event.get("type") == "message":
                payload = {**event, "message": {**event["message"], "mine": event["message"]["senderRole"] == role}}
            try:
                await websocket.send_json(payload)
            except Exception:
                self.disconnect(event["pairId"], websocket, role)


chat_hub = ChatHub()
