"""Contournements pour les PC où Windows (Application Control) bloque certaines DLL."""
import sys
from unittest.mock import MagicMock


def stub_av():
    """faster_whisper importe `av` (lecture de fichiers audio) au démarrage.
    Nous lui passons des tableaux numpy venant du micro : on n'en a pas besoin.
    Si `av` est bloqué, on le remplace par des modules vides. Retourne True si remplacé."""
    try:
        import av  # noqa: F401
        return False
    except ImportError:
        for name in ("av", "av.audio", "av.audio.frame", "av.audio.resampler", "av.filter"):
            sys.modules[name] = MagicMock()
        return True