import numpy as np
import pytest

from noise_detect import config as C
from noise_detect import speakers_gmm as sg

SR = 16000


def _voice(f0, formants, seconds, seed):
    """Voix synthétique : harmoniques de f0 filtrées par des formants, avec rythme et hauteur variables."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    f = f0 * (1 + 0.05 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6)))     # intonation
    phase = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros_like(t)
    for k in range(1, 25):
        amp = sum(np.exp(-((k * f0 - F) / 250.0) ** 2) for F in formants)
        x += amp * np.sin(k * phase)
    env = 0.6 + 0.4 * np.sin(2 * np.pi * 3.5 * t + rng.uniform(0, 6))
    return (0.1 * x * env + 0.002 * rng.standard_normal(len(t))).astype(np.float32)


def _enroll_audio(f0, formants, seed):
    """Enregistrement d'enrôlement varié (comme une vraie voix : hauteur et timbre qui bougent)."""
    parts = [_voice(f0 * r, [F * r ** 0.5 for F in formants], 4, seed + i) for i, r in enumerate((0.92, 1.0, 1.08))]
    return np.concatenate(parts)


def test_numpy_gmm_matches_sklearn():
    try:
        from sklearn.mixture import GaussianMixture
    except Exception:                      # scikit-learn absent, ou bloqué par Windows (DLL)
        pytest.skip("scikit-learn indisponible sur cette machine")
    rng = np.random.default_rng(1)
    X = np.vstack([rng.normal(m, s, (300, 20)) for m, s in [(0, 1), (3, .5), (-2, 2)]])
    mine = sg.DiagGMM(8).fit(X)
    ref = GaussianMixture(8, covariance_type="diag", max_iter=150, reg_covar=1e-3, random_state=0).fit(X)
    assert abs(mine.score(X) - ref.score(X)) < 1.0
    assert mine.score(rng.normal(8, 1, (100, 20))) < mine.score(X) - 50     # voix étrangère : bien plus bas

def test_enroll_identify_and_reject(tmp_path, monkeypatch):
    monkeypatch.setattr(sg, "PROFILE_DIR", str(tmp_path))
    monkeypatch.setattr(C, "SPEAKERS", ["Ana", "Bea"])
    spk = sg.GmmSpeakerID()
    spk.enroll("Ana", _enroll_audio(120, [700, 1200], 1))
    spk.enroll("Bea", _enroll_audio(210, [400, 2400], 20))
    assert spk.identify(_voice(120, [700, 1200], 3, 11))[0] == "Ana"
    assert spk.identify(_voice(210, [400, 2400], 3, 12))[0] == "Bea"
    stranger = _voice(320, [1500, 3200], 3, 31)               # une voix qui ne ressemble à aucun profil
    assert spk.identify(stranger)[0] == "Inconnu"
    # les profils sont relus depuis le disque (fichiers .npz, sans pickle)
    again = sg.GmmSpeakerID()
    assert set(again.profiles) == {"Ana", "Bea"}
    assert again.identify(_voice(120, [700, 1200], 3, 13))[0] == "Ana"


def test_too_short_audio_is_unknown(tmp_path, monkeypatch):
    monkeypatch.setattr(sg, "PROFILE_DIR", str(tmp_path))
    monkeypatch.setattr(C, "SPEAKERS", ["Ana"])
    spk = sg.GmmSpeakerID()
    spk.enroll("Ana", _enroll_audio(120, [700, 1200], 1))
    assert spk.identify(np.zeros(1600, dtype=np.float32))[0] == "Inconnu"