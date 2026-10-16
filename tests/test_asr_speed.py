import types

import numpy as np

import noise_detect.asr as asr_mod


class Seg:
    def __init__(self, text, nsp=0.1, lp=-0.3):
        self.text, self.no_speech_prob, self.avg_logprob = text, nsp, lp


class FakeModel:
    """Simule Whisper : enregistre chaque appel pour compter les passes."""

    def __init__(self, detected, probs=None):
        self.calls, self.detected, self.probs = [], detected, probs

    def transcribe(self, audio, language=None, **kw):
        self.calls.append((language, kw))
        lang = language or self.detected
        info = types.SimpleNamespace(language=lang, all_language_probs=self.probs)
        return iter([Seg(f"texte en {lang}")]), info


def _asr(model):
    a = asr_mod.ASR.__new__(asr_mod.ASR)
    a.model = model
    return a


AUDIO = np.zeros(16000, dtype=np.float32)


def test_one_single_pass_when_language_is_allowed():
    m = FakeModel("fr")
    t = _asr(m).transcribe(AUDIO)
    assert len(m.calls) == 1 and t.language == "fr" and t.text == "texte en fr"
    assert m.calls[0][1]["beam_size"] == asr_mod.C.WHISPER_BEAM


def test_second_pass_only_when_language_is_not_allowed():
    m = FakeModel("sq", probs=[("sq", 0.5), ("ar", 0.3), ("fr", 0.1)])
    t = _asr(m).transcribe(AUDIO)
    assert [c[0] for c in m.calls] == [None, "ar"] and t.language == "ar"


def test_no_second_pass_when_nothing_allowed_is_available():
    m = FakeModel("sq", probs=[("sq", 0.9)])
    m.detect_language = lambda audio: ("sq", 0.9, [("sq", 0.9)])
    t = _asr(m).transcribe(AUDIO)
    assert len(m.calls) == 1 and t.language == "sq"


def test_passes_are_counted():
    m = FakeModel("fr")
    a = _asr(m)
    a.transcribe(AUDIO)
    assert a.last_passes == 1
    m2 = FakeModel("sq", probs=[("sq", 0.5), ("ar", 0.3)])
    a2 = _asr(m2)
    a2.transcribe(AUDIO)
    assert a2.last_passes == 2