"""Robustesse du SessionManager : démarrages multiples, analyse de fichier WAV,
identifiants stables, rechargement des voix, enregistrement des séances.

Les modèles lourds (Whisper, Resemblyzer) sont remplacés par des faux : ces tests
vérifient l'orchestration (threads, files, états), pas la qualité de l'analyse.
"""
from __future__ import annotations

import io
import json
import os
import threading
import time
import wave

import numpy as np
import pytest

import backend.services.session_manager as sm
from backend.core import settings
from backend.models.schemas import SessionStatus
from backend.services.session_manager import SessionManager
from noise_detect.classify import Transcript

SR = 16000


class FakeSpk:
    name = "faux"

    def __init__(self, who="Rajae"):
        self.who = who

    def identify(self, audio):
        return self.who, 0.9


class FakeASR:
    model_name = "faux"
    last_passes = 1

    def __init__(self):
        self.calls = 0

    def transcribe(self, audio):
        self.calls += 1
        return Transcript("le relais commande la lampe avec ESP32", 0.05, -0.1, "fr")


def _saved_session_ready(folder):
    """Vrai quand une séance est enregistrée et que son JSON est entièrement écrit."""
    try:
        files = list(folder.glob("seance_*.json"))
        return bool(files) and all(json.loads(f.read_text(encoding="utf-8")) for f in files)
    except (OSError, ValueError):
        return False


def _wait(cond, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


def _voice(seconds):
    """Signal qui ressemble à de la parole (harmoniques + modulation syllabique)."""
    t = np.arange(int(seconds * SR)) / SR
    v = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 12))
    return (0.2 * v * 0.5 * (1 + np.sin(2 * np.pi * 4 * t))).astype(np.float32)


def _wav_bytes(audio, sr=SR, channels=1, sampwidth=2):
    pcm = np.clip(audio, -1, 1)
    if channels > 1:
        pcm = np.repeat(pcm[:, None], channels, axis=1).reshape(-1)
    if sampwidth == 2:
        frames = (pcm * 32767).astype("<i2").tobytes()
    elif sampwidth == 3:
        ints = (pcm * 8388607).astype(np.int32)
        b = ints.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3]
        frames = b.tobytes()
    else:
        raise ValueError(sampwidth)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sr)
        wf.writeframes(frames)
    return buf.getvalue()


@pytest.fixture
def fake_models(monkeypatch, tmp_path):
    """Faux modèles + séances enregistrées dans un dossier temporaire."""
    asr = FakeASR()
    gate = threading.Event()
    gate.set()                                   # ouvert par défaut ; un test peut le fermer
    loads = []

    def fake_load():
        loads.append(1)
        gate.wait(5)
        return FakeSpk(), asr

    monkeypatch.setattr(sm, "_load_models", fake_load)
    monkeypatch.setattr(settings, "SESSIONS_DIR", str(tmp_path / "sessions"))
    return {"asr": asr, "gate": gate, "loads": loads, "dir": tmp_path / "sessions"}


@pytest.fixture
def mgr():
    m = SessionManager()
    yield m
    if m.is_active:
        m.stop()


def _workers():
    return [t for t in threading.enumerate() if t.name == "pipeline-worker" and t.is_alive()]


# --- bug : un 2e clic pendant le chargement lançait un 2e worker -------------------

def test_second_start_while_loading_is_refused(mgr, fake_models):
    fake_models["gate"].clear()                  # le chargement « dure »
    before = len(_workers())
    mgr.start("mic")
    assert mgr.status == SessionStatus.loading
    assert mgr.start("mic") == "Session déjà en cours"
    assert len(_workers()) - before == 1
    fake_models["gate"].set()
    assert _wait(lambda: mgr.status == SessionStatus.running)


def test_stop_during_loading_does_not_come_back_to_running(mgr, fake_models):
    fake_models["gate"].clear()
    mgr.start("mic")
    mgr.stop()
    fake_models["gate"].set()
    time.sleep(0.3)
    assert mgr.status == SessionStatus.stopped


def test_stop_then_start_old_worker_exits(mgr, fake_models):
    before = len(_workers())
    mgr.start("mic")
    assert _wait(lambda: mgr.status == SessionStatus.running)
    mgr.stop()
    mgr.start("mic")
    assert _wait(lambda: mgr.status == SessionStatus.running)
    # l'ancien worker voit SON événement d'arrêt et se termine (≤ 0,5 s)
    assert _wait(lambda: len(_workers()) - before == 1, timeout=3)


# --- bug : l'envoi d'un WAV lançait le mode démo (phrases inventées) ------------------

def test_wav_file_is_really_analysed_then_session_stops(mgr, fake_models):
    # 0,8 s de silence : au-delà du seuil de fin de phrase (20 blocs ≈ 0,64 s).
    silence = np.zeros(int(SR * 0.8), dtype=np.float32)
    audio = np.concatenate([silence, _voice(1.5), silence, _voice(1.5), silence])
    msg = mgr.process_wav_file(_wav_bytes(audio))
    assert "Analyse du fichier" in msg
    assert mgr._mode == "file"
    assert _wait(lambda: mgr.status == SessionStatus.stopped, timeout=15)
    texts = [h["texte"] for h in mgr.tracker.history_copy()]
    assert len(texts) == 2                                   # 2 phrases, aucune perdue
    assert all("relais" in t for t in texts)                # texte du (faux) Whisper, pas de démo
    assert fake_models["asr"].calls == 2
    # le statut passe à « stopped » avant l'écriture du fichier : attendre un JSON complet
    assert _wait(lambda: _saved_session_ready(fake_models["dir"]))
    saved = os.listdir(fake_models["dir"])                   # séance enregistrée
    assert len(saved) == 1 and saved[0].startswith("seance_")
    data = json.loads((fake_models["dir"] / saved[0]).read_text(encoding="utf-8"))
    assert data["mode"] == "file" and len(data["history"]) == 2


def test_long_wav_loses_no_segment_even_with_small_queue(mgr, fake_models, monkeypatch):
    monkeypatch.setattr(settings, "QUEUE_MAX", 1)
    silence = np.zeros(int(SR * 0.8), dtype=np.float32)
    parts = []
    for _ in range(5):
        parts += [_voice(1.0), silence]
    mgr.process_wav_file(_wav_bytes(np.concatenate(parts)))
    assert _wait(lambda: mgr.status == SessionStatus.stopped, timeout=20)
    assert len(mgr.tracker.history_copy()) == 5
    assert getattr(mgr.tracker, "dropped", 0) == 0


def test_wav_upload_refused_during_mic_session(mgr, fake_models):
    mgr.start("mic")
    with pytest.raises(RuntimeError):
        mgr.process_wav_file(_wav_bytes(_voice(1.0)))


def test_unreadable_wav_raises_value_error(mgr):
    with pytest.raises(ValueError):
        mgr.process_wav_file(b"RIFF" + b"\0" * 60)


# --- bug : identifiants recréés à chaque snapshot, langue et note perdues ----------

def test_history_ids_are_stable_and_keep_language(mgr):
    from noise_detect.stats import Tracker
    mgr._tracker = Tracker(["Rajae"])
    uid = mgr._tracker.add("Rajae", 60.0, "information", "bonjour à tous", "fr", "note", dur=1.0)
    a = mgr.get_snapshot().history
    b = mgr.get_snapshot().history
    assert a[0].id == b[0].id == uid
    assert a[0].language == "fr" and a[0].note == "note"
    assert mgr.get_snapshot(include_history=False).history == []


# --- bug : une voix enregistrée pendant la séance n'était pas reconnue --------------

def test_reload_speakers_swaps_engine_during_session(mgr, fake_models, monkeypatch):
    import noise_detect.speakers as sp
    mgr.start("mic")
    assert _wait(lambda: mgr.status == SessionStatus.running)
    monkeypatch.setattr(sp, "make_speaker_id", lambda: FakeSpk("Houda"))
    monkeypatch.setattr(settings, "SPEAKERS", ["Rajae", "Houda", "Nouvelle"])
    mgr.reload_speakers()
    assert _wait(lambda: mgr._spk.who == "Houda")
    assert "Nouvelle" in mgr.tracker.speakers
    assert mgr.tracker.speakers[-1] == "Inconnu"


def test_demo_session_is_not_saved(mgr, fake_models):
    mgr.start("demo")
    assert _wait(lambda: len(mgr.tracker.history_copy()) >= 1, timeout=5)
    mgr.stop()
    assert not fake_models["dir"].exists() or not os.listdir(fake_models["dir"])
