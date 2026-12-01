"""Vérification du jeton d'API optionnel (variable SOUNDSCOPE_API_TOKEN)."""
from __future__ import annotations

import hmac

from fastapi import WebSocket

from backend.core import settings


def token_ok(given: str | None) -> bool:
    """True si aucun jeton n'est exigé, ou si `given` est le bon (comparaison à temps constant)."""
    if not settings.API_TOKEN:
        return True
    return given is not None and hmac.compare_digest(given.encode(), settings.API_TOKEN.encode())


async def ws_token_ok(ws: WebSocket) -> bool:
    """Contrôle du jeton pour un WebSocket : ?token=... dans l'adresse (un navigateur ne peut pas
    ajouter d'en-tête à un WebSocket) ou en-tête x-api-token (application mobile, scripts).
    Ferme la connexion (code 1008 « violation de politique ») si le jeton est faux."""
    if token_ok(ws.query_params.get("token") or ws.headers.get("x-api-token")):
        return True
    await ws.close(code=1008)
    return False
