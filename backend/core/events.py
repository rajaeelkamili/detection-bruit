"""Événements de cycle de vie de l'application (startup / shutdown).

Le préchargement des modèles Whisper et du moteur d'identification vocale
est optionnel : il se fait au premier démarrage de session si pas fait ici.
"""
from __future__ import annotations

import logging

logger = logging.getLogger("soundscope.events")


async def on_startup():
    """Appelé au démarrage de FastAPI (lifespan)."""
    logger.info("SoundScope backend démarré")
    # Le préchargement des modèles est géré paresseusement dans session_manager
    # pour ne pas bloquer le démarrage si les dépendances lourdes sont absentes.


async def on_shutdown():
    """Appelé à l'arrêt de FastAPI."""
    # Arrêter la session si elle tourne encore
    from backend.services.session_manager import manager
    if manager.is_running:
        manager.stop()
    logger.info("SoundScope backend arrêté")

