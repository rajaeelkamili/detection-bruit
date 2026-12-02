import sys
import numpy as np
from noise_detect.speakers import _stub_webrtcvad, prep


def test_blocked_webrtcvad_is_replaced_by_stub(tmp_path, monkeypatch):
    (tmp_path / "webrtcvad.py").write_text("raise ImportError('DLL blocked')\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, "webrtcvad", raising=False)
    _stub_webrtcvad()
    try:
        import webrtcvad
        assert hasattr(webrtcvad, "Vad")
    finally:
        sys.modules.pop("webrtcvad", None)


def test_prep_raises_quiet_audio_but_never_lowers_loud_audio():
    quiet = np.full(16000, 0.001, dtype=np.float32)
    assert 0.02 < float(np.sqrt(np.mean(prep(quiet) ** 2))) < 0.05   # ~ -30 dBFS
    loud = np.full(16000, 0.5, dtype=np.float32)
    assert np.allclose(prep(loud), loud)


def test_falls_back_to_gmm_when_torch_is_blocked(monkeypatch):
    import noise_detect.speakers as sp

    class Blocked:
        def __init__(self):
            raise OSError("[WinError 4551] An Application Control policy has blocked this file")

    monkeypatch.setattr(sp.C, "SPEAKER_BACKEND", "resemblyzer")
    monkeypatch.setattr(sp, "SpeakerID", Blocked)
    assert sp.make_speaker_id().name == "gmm"

def test_team_gmm_profiles_are_used_when_no_resemblyzer_profile(tmp_path, monkeypatch):
    """Nouvel ordinateur : seuls les profils de profils_equipe/ (.gmm.npz) sont présents."""
    import noise_detect.speakers as sp
    (tmp_path / "Rajae.gmm.npz").write_bytes(b"x")
    assert sp._only_gmm_profiles(["Rajae", "Houda"], str(tmp_path)) is True
    (tmp_path / "Houda.npy").write_bytes(b"x")                  # un profil Resemblyzer existe
    assert sp._only_gmm_profiles(["Rajae", "Houda"], str(tmp_path)) is False
    assert sp._only_gmm_profiles(["Rajae"], str(tmp_path / "vide")) is False


def test_make_speaker_id_picks_gmm_for_team_profiles(monkeypatch):
    import noise_detect.speakers as sp
    monkeypatch.setattr(sp.C, "SPEAKER_BACKEND", "resemblyzer")
    # Pas de choix explicite : le test ne doit pas dépendre de la variable d'environnement SPEAKER_BACKEND.
    monkeypatch.setattr(sp.C, "SPEAKER_BACKEND_EXPLICIT", False)
    monkeypatch.setattr(sp, "_only_gmm_profiles", lambda: True)

    class MustNotLoad:
        def __init__(self):
            raise AssertionError("Resemblyzer ne doit pas être chargé")

    monkeypatch.setattr(sp, "SpeakerID", MustNotLoad)
    assert sp.make_speaker_id().name == "gmm"


def test_explicit_resemblyzer_choice_wins_over_team_gmm_profiles(monkeypatch):
    """SPEAKER_BACKEND=resemblyzer explicite : on doit pouvoir réenregistrer les voix avec
    Resemblyzer même si seuls les profils GMM de l'équipe existent."""
    import noise_detect.speakers as sp
    monkeypatch.setattr(sp.C, "SPEAKER_BACKEND", "resemblyzer")
    monkeypatch.setattr(sp.C, "SPEAKER_BACKEND_EXPLICIT", True)
    monkeypatch.setattr(sp, "_only_gmm_profiles", lambda: True)

    class FakeResemblyzer:
        name = "resemblyzer"

    monkeypatch.setattr(sp, "SpeakerID", FakeResemblyzer)
    assert sp.make_speaker_id().name == "resemblyzer"
