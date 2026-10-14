import numpy as np
from noise_detect.levels import rms_dbfs, to_db
from noise_detect.classify import Transcript, classify
from noise_detect.stats import Tracker
from noise_detect.pipeline import process_window


def test_full_scale_sine_is_minus3dbfs():
    t = np.linspace(0, 1, 16000, endpoint=False)
    assert abs(rms_dbfs(np.sin(2 * np.pi * 1000 * t)) + 3.01) < 0.05


def test_db_is_bounded():
    assert to_db(np.zeros(100)) == 0.0
    assert to_db(np.ones(100), offset=200) == 120.0


def test_classify():
    assert classify(Transcript("bonjour à tous les amis", 0.1, -0.3)) == "information"
    assert classify(Transcript("hmm", 0.1, -0.3)) == "bruit"
    assert classify(Transcript("bonjour à tous les amis", 0.9, -0.3)) == "bruit"
    assert classify(Transcript("bonjour à tous les amis", 0.1, -2.0)) == "bruit"


class FakeSpk:
    def identify(self, a): return "H1", 0.9


class FakeASR:
    def transcribe(self, a): return Transcript("le relais commande la lampe avec ESP32", 0.1, -0.2, "fr")


def test_pipeline_counts_and_ignores_silence():
    tr = Tracker(["H1", "H2"])
    tt = np.arange(48000) / 16000
    voice = sum(np.sin(2 * np.pi * 140 * k * tt) / k for k in range(1, 12))
    loud = (0.2 * voice * 0.5 * (1 + np.sin(2 * np.pi * 4 * tt))).astype("float32")   # voix synthétique
    assert process_window(loud, tr, FakeSpk(), FakeASR())
    assert not process_window(np.zeros(48000, "float32"), tr, FakeSpk(), FakeASR())
    snap, _ = tr.snapshot()
    assert snap["H1"]["info_pct"] == 100 and snap["H1"]["n"] == 1
    assert snap["H2"]["n"] == 0


def test_windower_cuts_continuous_stream():
    from noise_detect.pipeline import Windower
    w = Windower(100)
    assert w.push(np.ones(60)) == []
    out = w.push(np.ones(250))            # 310 échantillons au total
    assert len(out) == 3 and all(len(x) == 100 for x in out)
    assert len(w.buf) == 10               # le reste attend la fenêtre suivante


def test_batch_summary():
    import test_batch as tb
    rows = [{"categorie": "A", "ok": True}, {"categorie": "A", "ok": False},
            {"categorie": "B", "ok": True}]
    par, rates = tb.summarize(rows)
    assert par == {"A": [1, 2], "B": [1, 1]} and len(rates) == 1
    assert len({s[0] for s in tb.SCENARIOS}) == len(tb.SCENARIOS)   # ids uniques


def test_short_phrases_need_high_confidence():
    assert classify(Transcript("كيف حالك؟", 0.07, -0.28)) == "information"   # 2 mots, très sûr
    assert classify(Transcript("Thank you.", 0.5, -0.9)) == "bruit"           # 2 mots, peu sûr
    assert classify(Transcript("We", 0.35, -0.36)) == "bruit"                 # 1 mot


def test_pick_language_restricts_to_allowed():
    from noise_detect.asr import pick_language
    probs = [("sq", 0.50), ("ar", 0.30), ("fr", 0.10), ("en", 0.05)]
    assert pick_language(probs, ["fr", "ar", "en"]) == "ar"
    assert pick_language({"sq": 0.9}, ["fr", "ar", "en"]) is None