import numpy as np
from noise_detect.classify import Transcript
from noise_detect.pipeline import process_segment
from noise_detect.stats import Tracker

SR = 16000


class Spk:
    def identify(self, a):
        return "H1", 0.9


class Asr:
    def __init__(self, t):
        self.t = t

    def transcribe(self, a):
        return self.t


def _run(audio, transcript):
    tr = Tracker(["H1"])
    assert process_segment(audio, tr, Spk(), Asr(transcript))
    return tr.snapshot()[1][0]["type"]


def _voice():
    t = np.arange(2 * SR) / SR
    v = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 12))
    return (0.2 * v * 0.5 * (1 + np.sin(2 * np.pi * 4 * t))).astype(np.float32)


def test_real_looking_speech_is_information():
    assert _run(_voice(), Transcript("le relais commande la lampe avec ESP32", 0.1, -0.2, "fr")) == "information"


def test_sustained_tone_without_words_is_a_scream():
    t = np.arange(2 * SR) / SR
    tone = (0.3 * np.sin(2 * np.pi * 900 * t)).astype(np.float32)
    assert _run(tone, Transcript("", 1.0, -5.0, "fr")) == "cri"


def test_short_invented_text_on_noise_is_noise():
    noise = (0.3 * np.random.default_rng(0).standard_normal(2 * SR)).astype(np.float32)
    assert _run(noise, Transcript("ok merci", 0.1, -0.2, "fr")) == "bruit"


def test_whisper_is_loaded_only_once_even_if_started_twice(monkeypatch):
    import noise_detect.asr as asr_mod
    import noise_detect.pipeline as pl
    import noise_detect.speakers as sp
    loads = []

    class FakeASR:
        def __init__(self):
            loads.append(1)

    monkeypatch.setattr(asr_mod, "ASR", FakeASR)
    monkeypatch.setattr(sp, "make_speaker_id", lambda: "spk")
    monkeypatch.setattr(pl, "_ASR_CACHE", {})
    a = pl._load_models()
    b = pl._load_models()
    assert len(loads) == 1 and a[1] is b[1] and a[0] == "spk"


def test_asr_falls_back_to_smaller_model_when_memory_is_short(monkeypatch):
    import sys
    import types
    import noise_detect.asr as asr_mod
    tried = []

    class FakeWhisper:
        def __init__(self, name, **kw):
            tried.append(name)
            if name == "small":
                raise RuntimeError("mkl_malloc: failed to allocate memory")

    fake = types.ModuleType("faster_whisper")
    fake.WhisperModel = FakeWhisper
    monkeypatch.setitem(sys.modules, "faster_whisper", fake)
    monkeypatch.setattr(asr_mod.C, "WHISPER_MODEL", "small")
    a = asr_mod.ASR()
    assert tried == ["small", "base"] and a.model_name == "base"


def test_noise_is_not_attributed_to_anyone():
    noise = (0.3 * np.random.default_rng(0).standard_normal(2 * SR)).astype(np.float32)
    tr = Tracker(["H1"])
    process_segment(noise, tr, Spk(), Asr(Transcript("", 1.0, -5.0, "fr")))
    assert tr.snapshot()[1][0]["personne"] == "Inconnu"


def test_off_topic_speech_is_chatter_not_information():
    assert _run(_voice(), Transcript("tu as vu le match hier soir avec tout le monde", 0.1, -0.2, "fr")) == "bavardage"


def test_session_topic_makes_a_phrase_count_as_information():
    tr = Tracker(["H1"])
    tr.topic_text = "pizza"
    process_segment(_voice(), tr, Spk(), Asr(Transcript("on commande une pizza ce soir", 0.1, -0.2, "fr")))
    assert tr.snapshot()[1][0]["type"] == "information"


def test_timing_of_each_step_is_recorded():
    tr = Tracker(["H1"])
    process_segment(_voice(), tr, Spk(), Asr(Transcript("le relais commande la lampe", 0.1, -0.2, "fr")))
    t = tr.timing
    assert set(t) == {"audio", "acoustique", "voix", "texte", "passes"} and abs(t["audio"] - 2.0) < 1e-6


def test_real_speech_judged_as_noise_by_acoustics_is_still_identified():
    noise_like = (0.3 * np.random.default_rng(1).standard_normal(2 * SR)).astype(np.float32)     # l'acoustique dit « bruit »
    tr = Tracker(["H1"])
    process_segment(noise_like, tr, Spk(), Asr(Transcript("le relais commande la lampe avec ESP32 ici", 0.1, -0.2, "fr")))
    row = tr.snapshot()[1][0]
    assert row["personne"] == "H1" and row["type"] == "information"          # Whisper a bien reconnu de la parole