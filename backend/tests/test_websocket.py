"""Tests des WebSockets et streaming audio."""
from __future__ import annotations

import io
import numpy as np


def test_dashboard_websocket(client, clean_session):
    """Connexion au WebSocket dashboard et réception du premier snapshot."""
    with client.websocket_connect("/ws/dashboard") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "snapshot"
        assert "data" in msg
        assert "status" in msg["data"]


def test_audio_websocket_stream(client, clean_session):
    """Envoi de chunks binaires Int16 mono 16 kHz sur /ws/audio."""
    clean_session.start("mic")

    # Générer 5 chunks de ~100 ms (1600 échantillons Int16 = 3200 octets)
    chunk_samples = 1600
    chunk_bytes = (np.zeros(chunk_samples, dtype=np.int16)).tobytes()

    with client.websocket_connect("/ws/audio") as ws:
        for _ in range(5):
            ws.send_bytes(chunk_bytes)

    clean_session.stop()


def test_demo_wav_upload(client, sample_wav_bytes, clean_session, monkeypatch):
    """Un fichier WAV envoyé est analysé par le vrai moteur (mode « file »), pas par la démo."""
    import backend.services.session_manager as sm
    from noise_detect.classify import Transcript

    class FakeSpk:
        name = "faux"

        def identify(self, audio):
            return "Rajae", 0.9

    class FakeASR:
        model_name = "faux"

        def transcribe(self, audio):
            return Transcript("le relais commande la lampe", 0.05, -0.1, "fr")

    monkeypatch.setattr(sm, "_load_models", lambda: (FakeSpk(), FakeASR()))

    files = {"file": ("test.wav", io.BytesIO(sample_wav_bytes), "audio/wav")}
    res = client.post("/api/session/demo-wav", files=files)
    assert res.status_code == 200
    assert res.json()["ok"] is True
    assert clean_session._mode == "file"


def test_wav_upload_rejects_non_wav(client, clean_session):
    files = {"file": ("test.wav", io.BytesIO(b"RIFF" + b"x" * 100), "audio/wav")}
    res = client.post("/api/session/demo-wav", files=files)
    assert res.status_code == 400

