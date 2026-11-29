"""Réglage du seuil d'identification depuis l'interface."""
import json

from noise_detect import config as C
from noise_detect import voices


def test_apply_threshold_saves_and_applies(tmp_path, monkeypatch):
    path = tmp_path / "threshold.json"
    monkeypatch.setattr(voices, "threshold_path", lambda: str(path))
    old = C.GMM_ACCEPT_OFFSET
    try:
        key, val = voices.apply_threshold("gmm", 0.4567)
        assert (key, val) == ("GMM_ACCEPT_OFFSET", 0.457)
        assert C.GMM_ACCEPT_OFFSET == 0.457
        assert json.loads(path.read_text(encoding="utf-8"))["GMM_ACCEPT_OFFSET"] == 0.457
    finally:
        C.GMM_ACCEPT_OFFSET = old


def test_saved_threshold_is_loaded_at_startup(tmp_path):
    path = tmp_path / "threshold.json"
    path.write_text(json.dumps({"GMM_ACCEPT_OFFSET": 0.9}), encoding="utf-8")
    old = C.GMM_ACCEPT_OFFSET
    try:
        C._load_threshold_overrides(str(path))
        assert C.GMM_ACCEPT_OFFSET == 0.9
    finally:
        C.GMM_ACCEPT_OFFSET = old


def test_missing_or_broken_threshold_file_is_ignored(tmp_path):
    old = C.GMM_ACCEPT_OFFSET
    C._load_threshold_overrides(str(tmp_path / "absent.json"))
    (tmp_path / "bad.json").write_text("pas du json", encoding="utf-8")
    C._load_threshold_overrides(str(tmp_path / "bad.json"))
    assert C.GMM_ACCEPT_OFFSET == old