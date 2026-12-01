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
SEND_TIMEOUT_S = 2.0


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

    async def _send_one(self, ws: WebSocket, data: str) -> WebSocket | None:
        """Envoie à un client ; retourne le client s'il est mort ou trop lent."""
        try:
            await asyncio.wait_for(ws.send_text(data), timeout=SEND_TIMEOUT_S)
            return None
        except Exception:
            return ws

    async def _send_to_all(self, data: str):
        """Envoie un message texte à tous les clients connectés, EN PARALLÈLE.

        Avant, les envois se faisaient l'un après l'autre sans limite de temps : un
        téléphone au Wi-Fi faible retardait tous les autres écrans. Un client qui ne
        reçoit pas un message en SEND_TIMEOUT_S secondes est déconnecté (il se
        reconnectera tout seul et recevra un snapshot complet)."""
        clients = list(self._clients)              # copie : la liste peut changer pendant l'envoi
        results = await asyncio.gather(*(self._send_one(ws, data) for ws in clients))
        for ws in results:
            if ws is not None:
                self.disconnect(ws)
                try:
                    await ws.close()
                except Exception:
                    pass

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
        fut = asyncio.run_coroutine_threadsafe(self.broadcast_dict(message), self._loop)
        fut.add_done_callback(_log_failure)


def _log_failure(fut):
    """Une erreur dans un envoi planifié depuis un thread était perdue en silence."""
    if not fut.cancelled() and fut.exception() is not None:
        logger.warning("Diffusion WebSocket échouée : %s", fut.exception())


# Instance unique
dashboard_manager = ConnectionManager()

