"""Router configuration — lecture et mise à jour des réglages."""
from __future__ import annotations

from fastapi import APIRouter

from backend.core import settings
from backend.models.schemas import AppConfig, ConfigPatch, OkResponse

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("", response_model=AppConfig)
async def get_config():
    """Retourne la configuration actuelle."""
    return AppConfig(
        app_name=settings.APP_NAME,
        silence_db=settings.SILENCE_DB,
        max_db=settings.MAX_DB,
        whisper_model=settings.WHISPER_MODEL,
        speaker_backend=settings.SPEAKER_BACKEND,
        languages=settings.LANGUAGES,
        speakers=settings.SPEAKERS,
        topic_filter=settings.TOPIC_FILTER,
        use_lexicon=settings.use_lexicon,
        calib_offset_db=settings.CALIB_OFFSET_DB,
    )


@router.patch("", response_model=OkResponse)
async def update_config(patch: ConfigPatch):
    """Met à jour partiellement les paramètres runtime."""
    if patch.topic_text is not None:
        settings.topic_text = patch.topic_text
    if patch.anchors is not None:
        settings.anchors = patch.anchors
    if patch.use_lexicon is not None:
        settings.use_lexicon = patch.use_lexicon
    if patch.silence_db is not None:
        settings.SILENCE_DB = patch.silence_db   # écrit dans noise_detect.config (lu par le moteur)

    # Synchroniser également avec le tracker actif s'il existe
    from backend.services.session_manager import manager
    if manager.tracker:
        if patch.topic_text is not None:
            manager.tracker.topic_text = patch.topic_text
        if patch.anchors is not None:
            manager.tracker.anchors = patch.anchors
        if patch.use_lexicon is not None:
            manager.tracker.use_lexicon = patch.use_lexicon

    return OkResponse(message="Configuration mise à jour")

