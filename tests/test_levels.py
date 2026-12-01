import numpy as np

from noise_detect import config as C
from noise_detect.levels import to_db


def test_calibration_change_applies_without_restart(monkeypatch):
    """Avant, l'étalonnage était figé à l'import : un réglage fait depuis l'interface
    n'avait aucun effet sur les dB avant le redémarrage."""
    x = np.full(1600, 0.01, dtype=np.float32)          # -40 dBFS
    monkeypatch.setattr(C, "CALIB_OFFSET_DB", 90.0)
    assert abs(to_db(x) - 50.0) < 0.01
    monkeypatch.setattr(C, "CALIB_OFFSET_DB", 100.0)
    assert abs(to_db(x) - 60.0) < 0.01


def test_explicit_offset_still_works():
    x = np.full(1600, 0.01, dtype=np.float32)
    assert abs(to_db(x, offset=80.0) - 40.0) < 0.01
