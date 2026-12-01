"""Fixtures de test pytest pour SoundScope backend."""
from __future__ import annotations

import io
import os
import sys
import wave
import tempfile

import numpy as np
import pytest
from fastapi.testclient import TestClient

# Pas de préchargement de Whisper pendant les tests, et séances enregistrées dans un dossier
# temporaire (à définir AVANT d'importer le backend, qui lit ces variables au démarrage).
os.environ.setdefault("SOUNDSCOPE_PRELOAD", "0")
os.environ.setdefault("SOUNDSCOPE_SESSIONS_DIR", tempfile.mkdtemp(prefix="soundscope-sessions-"))

# Assurer l'accès au package backend et noise_detect
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.main import app
from backend.services.session_manager import manager


@pytest.fixture(scope="session")
def client():
    """Client de test FastAPI."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def clean_session():
    """Assure que la session est arrêtée avant et après chaque test."""
    if manager.is_active:
        manager.stop()
    yield manager
    if manager.is_active:
        manager.stop()


@pytest.fixture
def sample_wav_bytes():
    """Génère un flux d'octets WAV valide (16 kHz, mono, 16-bit, 1 seconde de sinus à 440 Hz)."""
    sample_rate = 16000
    duration_s = 1.0
    t = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    # Sinusoïde d'amplitude modérée
    signal = (0.5 * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(signal.tobytes())
    return buf.getvalue()

