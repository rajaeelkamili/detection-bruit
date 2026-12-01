"""WebSocket /ws/dashboard — push des mises à jour vers le navigateur (serveur → client).

À la connexion, un snapshot complet est envoyé. Ensuite, un snapshot est
envoyé toutes les 5 secondes tant que la session tourne. Les messages
utterance/status/error sont poussés en temps réel par le SessionManager.
"""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.core.security import ws_token_ok
from backend.services.session_manager import manager
from backend.services.ws_manager import dashboard_manager

logger = logging.getLogger("soundscope.ws.dashboard")
router = APIRouter()


@router.websocket("/ws/dashboard")
async def dashboard_websocket(ws: WebSocket):
    """Push des mises à jour JSON vers le navigateur."""
    if not await ws_token_ok(ws):
        return
    await dashboard_manager.connect(ws)

    # Envoyer le snapshot initial
    snapshot = manager.get_snapshot()
    await ws.send_json({"type": "snapshot", "data": snapshot.model_dump()})

    try:
        while True:
            # On ne reçoit rien du client, mais on garde la connexion vivante
            # avec un ping périodique et on envoie des snapshots réguliers.
            try:
                # Attendre un éventuel message du client (keepalive/ping)
                # Timeout court pour pouvoir envoyer des snapshots périodiques
                await asyncio.wait_for(ws.receive_text(), timeout=5.0)
            except asyncio.TimeoutError:
                # Pas de message reçu → envoyer un snapshot périodique si actif
                if manager.is_running:
                    # statistiques seulement : les phrases arrivent déjà une par une
                    snap = manager.get_snapshot(include_history=False)
                    await ws.send_json({"type": "snapshot", "data": snap.model_dump()})
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error("Erreur WebSocket dashboard : %s", e)
    finally:
        dashboard_manager.disconnect(ws)

