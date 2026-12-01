"""Événements de cycle de vie de l'application (startup / shutdown).

Whisper est préchargé en arrière-plan au démarrage (SOUNDSCOPE_PRELOAD=0 pour
le désactiver) : le serveur répond tout de suite, et le premier clic sur
« Démarrer » n'attend plus le chargement. /health indique quand c'est prêt.
"""
from __future__ import annotations

import logging

logger = logging.getLogger("soundscope.events")


async def on_startup():
    """Appelé au démarrage de FastAPI (lifespan)."""
    logger.info("SoundScope backend démarré")
    from backend.core import settings
    if settings.PRELOAD_MODELS:
        from backend.services.session_manager import preload_models
        preload_models()               # thread en arrière-plan : ne bloque pas le démarrage


async def on_shutdown():
    """Appelé à l'arrêt de FastAPI."""
    # Arrêter la session si elle tourne encore
    from backend.services.session_manager import manager
    if manager.is_active:
        manager.stop()                 # enregistre aussi la séance dans sessions/
    logger.info("SoundScope backend arrêté")

