import numpy as np
from noise_detect import config as C
from noise_detect.segmenter import Segmenter


def _blocks(x):
    return [x[i:i + C.BLOCK] for i in range(0, len(x) - C.BLOCK + 1, C.BLOCK)]


def _stream(parts):
    seg, out = Segmenter(), []
    for x in parts:
        for b in _blocks(x):
            done, _ = seg.push(b)
            if done is not None:
                out.append(done)
    return out


def test_one_phrase_between_silences_gives_one_segment():
    sr = C.SAMPLE_RATE
    rng = np.random.default_rng(0)
    quiet = lambda s: (0.002 * rng.standard_normal(int(s * sr))).astype(np.float32)
    t = np.arange(int(1.5 * sr)) / sr
    voice = (0.15 * np.sin(2 * np.pi * 200 * t)).astype(np.float32)
    out = _stream([quiet(1.0), voice, quiet(1.5)])
    assert len(out) == 1
    assert len(out[0]) >= 1.5 * sr                      # la phrase entière, avec un peu de marge


def test_silence_alone_gives_nothing():
    rng = np.random.default_rng(1)
    quiet = (0.002 * rng.standard_normal(5 * C.SAMPLE_RATE)).astype(np.float32)
    assert _stream([quiet]) == []

def test_short_breath_does_not_cut_the_phrase():
    """Une respiration de 0,5 s au milieu d'une phrase ne doit pas la couper en deux morceaux
    (sinon Whisper et l'empreinte vocale travaillent sur des bouts de 1 s sans contexte)."""
    sr = C.SAMPLE_RATE
    rng = np.random.default_rng(2)
    quiet = lambda s: (0.002 * rng.standard_normal(int(s * sr))).astype(np.float32)
    t = np.arange(int(1.2 * sr)) / sr
    voice = (0.15 * np.sin(2 * np.pi * 200 * t)).astype(np.float32)
    out = _stream([quiet(1.0), voice, quiet(0.5), voice, quiet(1.5)])
    assert len(out) == 1
    assert len(out[0]) >= 2.9 * sr
