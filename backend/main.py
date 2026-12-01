"""Point d'entrée principal de l'application FastAPI — SoundScope Backend.

Pour lancer en développement :
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys

logging.basicConfig(level=os.environ.get("SOUNDSCOPE_LOG_LEVEL", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Assurer l'inclusion de la racine du projet dans le PYTHONPATH
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.core import settings
from backend.core.events import on_startup, on_shutdown
from backend.services.ws_manager import dashboard_manager
from backend.routers import (
    archive,
    audio_ws,
    dashboard_ws,
    session,
    speakers,
    config,
    export,
    llm,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Cycle de vie FastAPI : associe la boucle asyncio au ws_manager et gère startup/shutdown."""
    loop = asyncio.get_running_loop()
    dashboard_manager.set_loop(loop)
    await on_startup()
    try:
        yield
    finally:
        await on_shutdown()


app = FastAPI(
    title=settings.APP_NAME,
    description="Backend FastAPI pour l'analyse sonore et transcription de salle de classe en temps réel.",
    version="0.1.0",
    lifespan=lifespan,
)

# Configuration CORS
# NOTE IMPORTANTE : getUserMedia exige un contexte sécurisé (HTTPS) en dehors de localhost.
# Permet tous les ports locaux en dev (5173, 5174, etc.) via regex et supporte SOUNDSCOPE_CORS_ORIGIN.
cors_origins = [settings.CORS_ORIGIN] if settings.CORS_ORIGIN else []
cors_origins = list(dict.fromkeys(cors_origins + settings.CORS_ORIGINS))

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentification légère optionnelle (variable SOUNDSCOPE_API_TOKEN).
# Les WebSockets ne passent pas par ce middleware : ils vérifient le jeton eux-mêmes
# (backend.core.security.ws_token_ok). Les requêtes OPTIONS (pré-vérification CORS du
# navigateur, qui n'envoie jamais d'en-tête personnalisé) doivent passer, sinon le site
# web est bloqué dès que le jeton est activé.
if settings.API_TOKEN:
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.responses import JSONResponse

    from backend.core.security import token_ok

    _PUBLIC = ("/", "/health")

    class _TokenMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request, call_next):
            path = request.url.path
            if (request.method == "OPTIONS" or path in _PUBLIC
                    or path.startswith("/docs") or path.startswith("/openapi")):
                return await call_next(request)
            # en-tête x-api-token, ou ?token=... (liens de téléchargement CSV / Markdown)
            if not token_ok(request.headers.get("x-api-token") or request.query_params.get("token")):
                return JSONResponse({"detail": "token invalide"}, status_code=401)
            return await call_next(request)

    app.add_middleware(_TokenMiddleware)

# Rate limiting optionnel (variable SOUNDSCOPE_RATE_LIMIT = requêtes/minute par IP, 0 = désactivé)
_rate = int(os.environ.get("SOUNDSCOPE_RATE_LIMIT", "0") or 0)
if _rate > 0:
    import time as _t
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.responses import JSONResponse

    class _RateLimitMiddleware(BaseHTTPMiddleware):
        def __init__(self, app):
            super().__init__(app)
            self.hits = {}

        async def dispatch(self, request, call_next):
            ip = request.client.host if request.client else "unknown"
            now = _t.time()
            window = self.hits.setdefault(ip, [])
            window[:] = [t for t in window if now - t < 60]
            if len(window) >= _rate:
                return JSONResponse({"detail": "trop de requêtes"}, status_code=429)
            window.append(now)
            return await call_next(request)

    app.add_middleware(_RateLimitMiddleware)

# Enregistrement des routeurs
app.include_router(audio_ws.router)
app.include_router(dashboard_ws.router)
app.include_router(session.router)
app.include_router(archive.router)
app.include_router(speakers.router)
app.include_router(config.router)
app.include_router(export.router)
app.include_router(llm.router)


@app.get("/", tags=["health"])
async def root():
    """Vérification de l'état du serveur."""
    from backend.services.session_manager import MODELS_STATE
    return {
        "app": settings.APP_NAME,
        "status": "online",
        "version": "0.1.0",
        "models": MODELS_STATE["state"],
    }


@app.get("/health", tags=["health"])
async def health():
    """État détaillé : modèles chargés ? séance en cours ? clients connectés ?
    Utile avant une démo : « models » doit valoir « ready »."""
    from backend.services.session_manager import MODELS_STATE, manager
    return {
        "status": "online",
        "models": MODELS_STATE["state"],
        "models_error": MODELS_STATE["error"],
        "session": manager.status.value,
        "dashboard_clients": dashboard_manager.client_count,
    }

