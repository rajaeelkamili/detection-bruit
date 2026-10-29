"""Service locuteurs — wrappe noise_detect/voices.py pour l'API REST.

Toutes les opérations (ajout, suppression, enrôlement, test rapide)
passent par les fonctions existantes de noise_detect sans les réécrire.
La seule adaptation est la lecture d'un fichier WAV uploadé (multipart)
au lieu d'un enregistrement sounddevice côté serveur.
"""
from __future__ import annotations

import io
import logging
import wave
from datetime import datetime, timezone

import numpy as np

from backend.core import settings
from backend.models.schemas import (
    EnrollResult,
    QuickTestResult,
    SpeakerProfile,
    SpeakerBackend,
)

logger = logging.getLogger("soundscope.speakers")


def _wav_to_float32(wav_bytes: bytes) -> np.ndarray:
    """Convertit un fichier WAV binaire en tableau float32 mono 16 kHz."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())

    if sampwidth == 2:
        audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    elif sampwidth == 4:
        audio = np.frombuffer(frames, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Format WAV non supporté : {sampwidth * 8} bits")

    if n_channels > 1:
        audio = audio.reshape(-1, n_channels).mean(axis=1)

    # Rééchantillonnage naïf si nécessaire
    if framerate != settings.SAMPLE_RATE:
        ratio = settings.SAMPLE_RATE / framerate
        indices = np.arange(0, len(audio), 1 / ratio).astype(int)
        indices = indices[indices < len(audio)]
        audio = audio[indices]

    return audio


def list_speakers() -> list[SpeakerProfile]:
    """Liste des personnes avec leur état de profil."""
    from noise_detect import voices

    profiles = []
    for name in settings.SPEAKERS:
        info = voices.profile_info(name)
        backend = None
        if info.get("engine"):
            try:
                backend = SpeakerBackend(info["engine"])
            except ValueError:
                backend = None

        enrolled_at = None
        if info.get("when"):
            enrolled_at = datetime.fromtimestamp(info["when"], tz=timezone.utc)

        profiles.append(SpeakerProfile(
            name=name,
            enrolled=info.get("exists", False),
            backend=backend,
            enrolled_at=enrolled_at,
            quality=info.get("quality", ""),
            frames=info.get("frames"),
        ))
    return profiles


def get_profile(name: str) -> SpeakerProfile | None:
    """Information sur le profil vocal d'une personne."""
    if name not in settings.SPEAKERS:
        return None
    from noise_detect import voices
    info = voices.profile_info(name)
    backend = None
    if info.get("engine"):
        try:
            backend = SpeakerBackend(info["engine"])
        except ValueError:
            pass
    enrolled_at = None
    if info.get("when"):
        enrolled_at = datetime.fromtimestamp(info["when"], tz=timezone.utc)
    return SpeakerProfile(
        name=name,
        enrolled=info.get("exists", False),
        backend=backend,
        enrolled_at=enrolled_at,
        quality=info.get("quality", ""),
        frames=info.get("frames"),
    )


def add_speaker(name: str) -> str:
    """Ajoute une personne. Retourne le nom validé. Lève ValueError si invalide."""
    from noise_detect import voices
    result = voices.add_person(name)
    settings.reload_speakers()
    return result


def remove_speaker(name: str):
    """Supprime une personne et son profil."""
    from noise_detect import voices
    voices.remove_person(name)
    settings.reload_speakers()


def enroll_from_wav(name: str, wav_bytes: bytes) -> EnrollResult:
    """Crée le profil vocal à partir d'un fichier WAV uploadé."""
    from noise_detect import voices

    if name not in settings.SPEAKERS:
        raise ValueError(f"Personne inconnue : {name}")

    audio = _wav_to_float32(wav_bytes)
    result = voices.enroll_audio(name, audio)

    return EnrollResult(
        name=result.get("name", name),
        db=round(result.get("db", 0.0), 1),
        frames=result.get("frames"),
        quality=result.get("quality", ""),
        engine=result.get("engine", ""),
        warnings=result.get("warnings", []),
    )


def quick_test_from_wav(wav_bytes: bytes) -> QuickTestResult:
    """Test rapide « Qui parle ? » à partir d'un fichier WAV uploadé."""
    from noise_detect import voices

    audio = _wav_to_float32(wav_bytes)
    result = voices.quick_identify(audio)

    return QuickTestResult(
        who=result.get("who", "Inconnu"),
        scores={k: round(v, 3) for k, v in result.get("scores", {}).items()},
        noise=result.get("noise", False),
        threshold=result.get("threshold", 0.0),
        db=round(result.get("db", 0.0), 1),
    )

