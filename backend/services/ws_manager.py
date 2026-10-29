"""Gestionnaire de connexions WebSocket /ws/dashboard.

Tient la liste des clients connectés et leur pousse des messages JSON.
Thread-safe via asyncio : les appels broadcast() sont planifiés sur la
boucle événementielle même s'ils proviennent d'un thread de travail.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger("soundscope.ws")


class ConnectionManager:
    """Gère les connexions WebSocket du dashboard."""

    def __init__(self):
        self._clients: list[WebSocket] = []
        self._loop: asyncio.AbstractEventLoop | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop):
        self._loop = loop

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._clients.append(ws)
        logger.info("Dashboard WS connecté (%d clients)", len(self._clients))

    def disconnect(self, ws: WebSocket):
        if ws in self._clients:
            self._clients.remove(ws)
        logger.info("Dashboard WS déconnecté (%d clients)", len(self._clients))

    @property
    def client_count(self) -> int:
        return len(self._clients)

    async def _send_to_all(self, data: str):
        """Envoie un message texte à tous les clients connectés."""
        dead: list[WebSocket] = []
        for ws in self._clients:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def broadcast_dict(self, message: dict[str, Any]):
        """Envoie un dict sérialisé en JSON à tous les clients."""
        if not self._clients:
            return
        text = json.dumps(message, ensure_ascii=False, default=str)
        await self._send_to_all(text)

    def broadcast_from_thread(self, message: dict[str, Any]):
        """Appel thread-safe : planifie le broadcast sur la boucle asyncio."""
        if self._loop is None or self._loop.is_closed():
            return
        asyncio.run_coroutine_threadsafe(self.broadcast_dict(message), self._loop)


# Instance unique
dashboard_manager = ConnectionManager()

