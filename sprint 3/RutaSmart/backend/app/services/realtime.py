import asyncio
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class TrackingHub:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, subprotocol: str | None = None) -> None:
        await websocket.accept(subprotocol=subprotocol)
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        async with self._lock:
            connections = tuple(self._connections)
        stale: list[WebSocket] = []
        for websocket in connections:
            try:
                await websocket.send_json(message)
            except Exception:
                logger.debug("Cerrando conexión WebSocket inactiva", exc_info=True)
                stale.append(websocket)
        for websocket in stale:
            await self.disconnect(websocket)


tracking_hub = TrackingHub()
