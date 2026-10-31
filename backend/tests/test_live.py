"""Sous-titres en direct : texte provisoire exposé dans le snapshot et alimentation du transcripteur."""
import time
import threading

import numpy as np

from backend.services.session_manager import SessionManager
from noise_detect import config as C
from noise_detect.stats import Tracker


def _manager_with_tracker():
    m = SessionManager()
    m._tracker = Tracker(["Rajae"])
    return m


def test_snapshot_exposes_fresh_live_text():
    m = _manager_with_tracker()
    m._tracker.live = {"who": "Rajae", "text": "bonjour tout le monde", "t": time.time()}
    snap = m.get_snapshot()
    assert snap.live is not None
    assert snap.live.who == "Rajae"
    assert "bonjour" in snap.live.text


def test_stale_live_text_is_hidden():
    m = _manager_with_tracker()
    m._tracker.live = {"who": "Rajae", "text": "vieux texte", "t": time.time() - 10}
    assert m.get_snapshot().live is None


def test_push_live_submits_extract_after_enough_speech():
    class FakeSegmenter:
        def snapshot(self):
            return np.zeros(int(C.LIVE_MIN_S * C.SAMPLE_RATE) + 1, dtype=np.float32)

    class FakeLive:
        def __init__(self):
            self.submitted = []

        def submit(self, audio):
            self.submitted.append(audio)

    m = _manager_with_tracker()
    m._segmenter, m._live = FakeSegmenter(), FakeLive()
    every = max(1, int(C.LIVE_EVERY_S * C.SAMPLE_RATE / C.BLOCK))
    for _ in range(every - 1):
        m._push_live(True)
    assert m._live.submitted == []
    m._push_live(True)
    assert len(m._live.submitted) == 1
    m._push_live(False)
    assert m._live_since == 0


def test_push_live_does_nothing_when_disabled():
    m = _manager_with_tracker()
    m._live = None
    m._push_live(True)
    assert m._live_since == 0

def test_feed_audio_keeps_leftover_samples_instead_of_padding_with_zeros():
    """Des paquets de 1600 échantillons (100 ms) ne doivent pas insérer de silence artificiel."""
    seen = []

    class FakeSegmenter:
        def push(self, block):
            seen.append(block.copy())
            return None, False

    m = _manager_with_tracker()
    m._segmenter = FakeSegmenter()
    m._status = m._status.__class__.running
    rng = np.random.default_rng(0)
    stream = (rng.integers(1000, 20000, size=1600 * 5)).astype(np.int16)
    for k in range(5):
        m.feed_audio(stream[k * 1600 : (k + 1) * 1600].tobytes())
    full = np.concatenate(seen) if seen else np.zeros(0)
    assert len(seen) == (1600 * 5) // C.BLOCK
    assert not (full == 0).any()
    expected = stream[: len(full)].astype(np.float32) / 32768.0
    assert np.allclose(full, expected)

def test_stream_captioner_turns_partials_into_live_text(monkeypatch):
    from noise_detect import stream_asr

    class FakeVosk:
        def __init__(self, *args, **kwargs):
            self.n = 0

        def feed(self, chunk):
            self.n += 1
            return ("bonjour tout" if self.n == 1 else "bonjour tout le monde"), False

    class FakeSpk:
        def identify(self, audio):
            return ("Rajae", 0.9)

    monkeypatch.setattr(stream_asr, "VoskStream", FakeVosk)
    tracker = Tracker(["Rajae"])
    got = []
    cap = stream_asr.StreamCaptioner("modele", tracker, FakeSpk(), threading.Event(), got.append)
    cap.submit(np.zeros(16000, dtype=np.float32))
    time.sleep(0.8)
    cap.feed(b"\0\0", True)
    time.sleep(0.5)
    cap.feed(b"\0\0", True)
    time.sleep(0.8)
    cap.close()
    assert got[-1]["text"] == "bonjour tout le monde"
    assert got[-1]["who"] == "Rajae"
    assert tracker.live["text"] == "bonjour tout le monde"


def test_find_model_uses_environment_variable(tmp_path, monkeypatch):
    from noise_detect import stream_asr

    monkeypatch.setenv("VOSK_MODEL_PATH", str(tmp_path))
    assert stream_asr.find_model() == str(tmp_path)

def _fake_captioner(monkeypatch):
    from noise_detect import stream_asr

    class FakeVosk:
        def __init__(self, *args, **kwargs):
            self.fed, self.resets = [], 0

        def feed(self, chunk):
            self.fed.append(chunk)
            return "texte", False

        def reset(self):
            self.resets += 1

    class FakeSpk:
        def identify(self, audio):
            return ("Rajae", 0.9)

    monkeypatch.setattr(stream_asr, "VoskStream", FakeVosk)
    tracker = Tracker(["Rajae"])
    cap = stream_asr.StreamCaptioner("modele", tracker, FakeSpk(), threading.Event(), lambda live: None)
    return cap, tracker


def test_silence_is_never_sent_to_vosk(monkeypatch):
    cap, tracker = _fake_captioner(monkeypatch)
    for _ in range(40):
        cap.feed(b"\x01\x00", False)
    time.sleep(0.6)
    cap.close()
    assert cap.vosk.fed == []
    assert tracker.live is None


def test_speech_start_replays_preroll_and_end_resets_vosk(monkeypatch):
    cap, tracker = _fake_captioner(monkeypatch)
    for _ in range(5):
        cap.feed(b"\x01\x00", False)
    cap.feed(b"\x02\x00", True)
    cap.feed(b"\x03\x00", True)
    cap.feed(b"\x04\x00", False)
    time.sleep(0.8)
    cap.close()
    sent = b"".join(cap.vosk.fed)
    assert sent.startswith(b"\x01\x00" * 5)
    assert b"\x02\x00\x03\x00" in sent
    assert cap.vosk.resets == 1