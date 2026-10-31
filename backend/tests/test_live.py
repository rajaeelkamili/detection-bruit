"""Sous-titres en direct : texte provisoire exposé dans le snapshot et alimentation du transcripteur."""
import time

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
