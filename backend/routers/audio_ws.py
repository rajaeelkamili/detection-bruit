"""WebSocket /ws/audio — réception de l'audio du navigateur (client → serveur).

Le client envoie des chunks binaires Int16 little-endian, mono, 16 kHz.
Le serveur ne renvoie rien sur ce canal.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.core.security import ws_token_ok
from backend.services.session_manager import manager

logger = logging.getLogger("soundscope.ws.audio")
router = APIRouter()


@router.websocket("/ws/audio")
async def audio_websocket(ws: WebSocket):
    """Reçoit le flux audio binaire du navigateur."""
    if not await ws_token_ok(ws):
        return
    await ws.accept()
    logger.info("Client audio connecté")

    try:
        while True:
            # Réception de données binaires (Int16 LE)
            data = await ws.receive_bytes()
            if data and manager.is_running:
                manager.feed_audio(data)
    except WebSocketDisconnect:
        logger.info("Client audio déconnecté")
    except Exception as e:
        logger.error("Erreur WebSocket audio : %s", e)

