"""Lecture des WAV envoyés par le navigateur : tous les formats courants."""
from __future__ import annotations

import io
import wave

import numpy as np
import pytest


from backend.services.audio_utils import resample, wav_to_float32

SR = 16000


def _wav_bytes(audio, sr=SR, channels=1, sampwidth=2):
    pcm = np.clip(audio, -1, 1)
    if channels > 1:
        pcm = np.repeat(pcm[:, None], channels, axis=1).reshape(-1)
    if sampwidth == 2:
        frames = (pcm * 32767).astype("<i2").tobytes()
    else:                                                 # 24 bits : 3 octets par échantillon
        ints = (pcm * 8388607).astype("<i4")
        frames = ints.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sr)
        wf.writeframes(frames)
    return buf.getvalue()


def _tone(sr, seconds=1.0, f=440.0):
    t = np.arange(int(sr * seconds)) / sr
    return (0.5 * np.sin(2 * np.pi * f * t)).astype(np.float32)


@pytest.mark.parametrize("sampwidth", [2, 3])
def test_16_and_24_bit_give_the_same_signal(sampwidth):
    x = _tone(SR)
    y = wav_to_float32(_wav_bytes(x, sampwidth=sampwidth))
    assert len(y) == len(x)
    assert np.max(np.abs(y - x)) < 1e-3


def test_stereo_is_mixed_down_to_mono():
    x = _tone(SR)
    y = wav_to_float32(_wav_bytes(x, channels=2))
    assert len(y) == len(x)
    assert np.max(np.abs(y - x)) < 1e-3


def test_44k_is_resampled_to_16k_without_aliasing():
    # 7 kHz à 44,1 kHz : l'ancienne méthode (un échantillon sur N) le repliait vers ~9 kHz
    # dans la bande 0-8 kHz ; un vrai rééchantillonnage le garde à 7 kHz.
    x = _tone(44100, f=7000.0)
    y = wav_to_float32(_wav_bytes(x, sr=44100))
    assert abs(len(y) - SR) <= 2
    spec = np.abs(np.fft.rfft(y))
    peak_hz = np.argmax(spec) * SR / len(y)
    assert abs(peak_hz - 7000) < 50


def test_resample_identity():
    x = _tone(SR)
    assert np.array_equal(resample(x, SR, SR), x)


def test_garbage_raises_value_error():
    with pytest.raises(ValueError):
        wav_to_float32(b"pas un wav du tout")
