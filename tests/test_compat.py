import sys
from noise_detect.compat import stub_av


def test_blocked_av_is_stubbed(tmp_path, monkeypatch):
    pkg = tmp_path / "av"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("raise ImportError('DLL blocked')\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    names = ("av", "av.audio", "av.audio.frame", "av.audio.resampler", "av.filter")
    for n in names:
        monkeypatch.delitem(sys.modules, n, raising=False)
    try:
        assert stub_av() is True
        from av.audio.frame import AudioFrame      # doit fonctionner avec le module vide
        assert AudioFrame is not None
    finally:
        for n in names:
            sys.modules.pop(n, None)