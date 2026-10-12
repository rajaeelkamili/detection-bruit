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