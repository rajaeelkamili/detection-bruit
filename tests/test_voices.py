import time

import numpy as np
import pytest

from noise_detect import config as C
from noise_detect import speakers as sp
from noise_detect import speakers_gmm as sg
from noise_detect import voices as V


@pytest.fixture
def roster(tmp_path, monkeypatch):
    monkeypatch.setattr(sg, "PROFILE_DIR", str(tmp_path))
    monkeypatch.setattr(sp, "PROFILE_DIR", str(tmp_path))
    monkeypatch.setattr(C, "SPEAKERS", ["Ana", "Bea"])
    return tmp_path


def test_add_and_remove_person_updates_roster_and_files(roster):
    assert V.add_person("  Chaimae ") == "Chaimae"
    assert C.SPEAKERS == ["Ana", "Bea", "Chaimae"]
    assert (roster / "roster.json").exists()
    (roster / "Bea.gmm.npz").write_bytes(b"x")
    V.remove_person("Bea")
    assert C.SPEAKERS == ["Ana", "Chaimae"] and not (roster / "Bea.gmm.npz").exists()


@pytest.mark.parametrize("bad", ["", "   ", "Inconnu", "inconnu", "a" * 21, "x/y", "bad<name>"])
def test_invalid_names_are_refused(roster, bad):
    with pytest.raises(ValueError):
        V.add_person(bad)


def test_duplicate_person_is_refused(roster):
    with pytest.raises(ValueError):
        V.add_person("Ana")


def test_arabic_names_are_accepted(roster):
    assert V.add_person("سلمى") == "سلمى"


def test_profile_info_and_quality(roster):
    assert V.profile_info("Ana")["exists"] is False
    np.savez(roster / "Ana.gmm.npz", w=np.ones(1), means=np.zeros((1, 2)), var=np.ones((1, 2)), thr=0.0, frames=1748)
    info = V.profile_info("Ana")
    assert info["exists"] and info["engine"] == "gmm" and info["frames"] == 1748 and info["quality"] == "Excellente"
    assert V.quality(700) == "Bonne" and V.quality(100).startswith("Courte")
    V.delete_profile("Ana")
    assert V.profile_info("Ana")["exists"] is False


class FakeSpk:
    name = "gmm"
    default_threshold = 1.0

    def __init__(self, profiles=("Ana",)):
        self.profiles = {n: None for n in profiles}

    def enroll(self, name, audio):
        return {"images": 1500, "seuil": -3.0}

    def scores(self, audio):
        return {"Ana": 2.5, "Bea": -0.4}


def _voice(seconds=2, amp=0.2):
    t = np.arange(int(seconds * 16000)) / 16000
    v = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 12))
    return (amp * v * 0.5 * (1 + np.sin(2 * np.pi * 4 * t))).astype(np.float32)


def test_enroll_audio_reports_quality_and_warns_about_silence():
    r = V.enroll_audio("Ana", _voice(), make=FakeSpk)
    assert r["quality"] == "Excellente" and r["frames"] == 1500 and r["warnings"] == []
    quiet = V.enroll_audio("Ana", np.zeros(32000, dtype=np.float32), make=FakeSpk)
    assert any("faible" in w for w in quiet["warnings"])


def test_quick_identify_decides_and_requires_profiles():
    r = V.quick_identify(_voice(), make=FakeSpk)
    assert r["who"] == "Ana" and r["scores"]["Ana"] == 2.5
    with pytest.raises(RuntimeError):
        V.quick_identify(_voice(), make=lambda: FakeSpk(profiles=()))


def _wait(rec, timeout=5):
    t = time.time()
    while not rec.done and time.time() - t < timeout:
        time.sleep(0.01)
    assert rec.done


def _source_of(seconds):
    def src(stop):
        x = _voice(seconds)
        for i in range(0, len(x), C.BLOCK):
            yield x[i:i + C.BLOCK]
    return src


def test_recorder_records_then_works_and_reports_progress():
    rec = V.Recorder("enroll", "Ana", 2, lambda a: {"n": len(a)}, source=_source_of(2.5)).start()
    _wait(rec)
    s = rec.snapshot()
    assert s["error"] is None and s["result"] == {"n": 32000} and s["progress"] == 1.0 and s["remaining"] == 0


def test_recorder_reports_a_missing_microphone():
    def broken(stop):
        raise OSError("Error querying device -1")
        yield
    rec = V.Recorder("enroll", "Ana", 2, lambda a: None, source=broken).start()
    _wait(rec)
    assert "OSError" in rec.snapshot()["error"]


def test_recorder_too_short_audio_is_an_error():
    rec = V.Recorder("enroll", "Ana", 5, lambda a: None, source=_source_of(1)).start()
    _wait(rec)
    assert "assez de son" in rec.snapshot()["error"]
