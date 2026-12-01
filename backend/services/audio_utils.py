"""Lecture des fichiers WAV envoyés par le navigateur (enrôlement, test rapide, analyse de fichier).

Un seul endroit pour convertir un WAV en float32 mono 16 kHz, quel que soit son format
(8, 16, 24 ou 32 bits, mono ou stéréo, n'importe quelle fréquence d'échantillonnage).
"""
from __future__ import annotations

import io
import wave
from math import gcd

import numpy as np


def _pcm_to_float32(frames: bytes, sampwidth: int) -> np.ndarray:
    """Échantillons PCM entiers -> float32 entre -1 et 1."""
    if sampwidth == 1:                                   # 8 bits : non signé
        return (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    if sampwidth == 2:
        return np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    if sampwidth == 3:                                   # 24 bits : 3 octets, signe étendu
        raw = np.frombuffer(frames, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        ints = raw[:, 0] | (raw[:, 1] << 8) | (raw[:, 2] << 16)
        ints = np.where(ints & 0x800000, ints - 0x1000000, ints)
        return ints.astype(np.float32) / 8388608.0
    if sampwidth == 4:
        return np.frombuffer(frames, dtype="<i4").astype(np.float32) / 2147483648.0
    raise ValueError(f"Format WAV non supporté : {sampwidth * 8} bits")


def resample(audio: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    """Rééchantillonnage avec filtre anti-repliement (garder un échantillon sur N
    déforme la voix : les aigus se replient dans les basses fréquences)."""
    if sr_in == sr_out or audio.size == 0:
        return audio.astype(np.float32)
    try:
        import soxr                                      # déjà dans requirements.txt
        return soxr.resample(audio, sr_in, sr_out).astype(np.float32)
    except ImportError:
        from scipy.signal import resample_poly
        g = gcd(sr_in, sr_out)
        return resample_poly(audio, sr_out // g, sr_in // g).astype(np.float32)


def wav_to_float32(wav_bytes: bytes, target_sr: int = 16000) -> np.ndarray:
    """Fichier WAV (octets) -> tableau float32 mono à `target_sr` Hz. Lève ValueError si illisible."""
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            n_channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
    except (wave.Error, EOFError) as e:
        raise ValueError(f"Fichier WAV illisible : {e}") from e

    audio = _pcm_to_float32(frames, sampwidth)
    if n_channels > 1:
        audio = audio[: len(audio) - len(audio) % n_channels].reshape(-1, n_channels).mean(axis=1)
    return resample(audio, framerate, target_sr)
