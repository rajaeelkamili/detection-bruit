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


def test_demo_wav_upload(client, sample_wav_bytes, clean_session):
    """Vérifie le traitement d'un fichier WAV en mode démo."""
    files = {"file": ("test.wav", io.BytesIO(sample_wav_bytes), "audio/wav")}
    res = client.post("/api/session/demo-wav", files=files)
    assert res.status_code == 200
    assert res.json()["ok"] is True

