"""Configuration centralisée du backend — wrappe noise_detect/config.py.

Lit les réglages depuis noise_detect.config et expose une instance unique
modifiable à l'exécution (topic, anchors, lexicon). Les variables
d'environnement ont priorité.
"""
from __future__ import annotations

import os
import sys

# Ajouter la racine du projet au path pour que « import noise_detect » fonctionne
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from noise_detect import config as _C  # noqa: E402 — import après modification du path


class Settings:
    """Réglages centralisés, lus depuis noise_detect.config au démarrage.
    Les champs runtime_* sont modifiables pendant la session via PATCH /api/config.
    """

    # --- Constantes (lecture seule, issues de noise_detect/config.py) ---
    APP_NAME: str = _C.APP_NAME
    SAMPLE_RATE: int = _C.SAMPLE_RATE
    MAX_DB: float = _C.MAX_DB
    WHISPER_MODEL: str = _C.WHISPER_MODEL
    SPEAKER_BACKEND: str = _C.SPEAKER_BACKEND
    LANGUAGES: list[str] = list(_C.LANGUAGES)
    SPEAKERS: list[str] = list(_C.SPEAKERS)
    QUEUE_MAX: int = _C.QUEUE_MAX
    TOPIC_FILTER: bool = _C.TOPIC_FILTER
    USE_LEXICON: bool = _C.USE_LEXICON
    BLOCK: int = _C.BLOCK

    # --- Réglages runtime (modifiables via l'API) ---
    topic_text: str = ""
    anchors: list[str] = []
    use_lexicon: bool = _C.USE_LEXICON

    # --- Réseau ---
    CORS_ORIGIN: str = os.environ.get("SOUNDSCOPE_CORS_ORIGIN", "http://localhost:5173")
    CORS_ORIGINS: list[str] = [o.strip() for o in os.environ.get("SOUNDSCOPE_CORS_ORIGINS", "").split(",") if o.strip()]
    API_TOKEN: str | None = os.environ.get("SOUNDSCOPE_API_TOKEN") or None
    HOST: str = os.environ.get("SOUNDSCOPE_HOST", "0.0.0.0")
    PORT: int = int(os.environ.get("SOUNDSCOPE_PORT", "8000"))

    # Ces deux réglages sont lus et écrits directement dans noise_detect.config :
    # le moteur (pipeline.py, levels.py) les lit là. Une copie locale ici ferait
    # qu'un changement via l'API resterait sans effet sur l'analyse.
    @property
    def SILENCE_DB(self) -> float:
        return float(_C.SILENCE_DB)

    @SILENCE_DB.setter
    def SILENCE_DB(self, value: float):
        _C.SILENCE_DB = float(value)

    @property
    def CALIB_OFFSET_DB(self) -> float:
        return float(_C.CALIB_OFFSET_DB)

    @CALIB_OFFSET_DB.setter
    def CALIB_OFFSET_DB(self, value: float):
        _C.CALIB_OFFSET_DB = float(value)

    # Préchargement de Whisper au démarrage du backend (0 pour le désactiver, ex. dans les tests)
    PRELOAD_MODELS: bool = os.environ.get("SOUNDSCOPE_PRELOAD", "1") == "1"

    # Dossier où chaque séance est enregistrée (JSON) quand on l'arrête
    SESSIONS_DIR: str = os.environ.get("SOUNDSCOPE_SESSIONS_DIR", os.path.join(_PROJECT_ROOT, "sessions"))

    def reload_speakers(self):
        """Recharge la liste SPEAKERS depuis noise_detect.config (après un ajout/suppression)."""
        self.SPEAKERS = list(_C.SPEAKERS)


# Instance unique (singleton)
settings = Settings()

