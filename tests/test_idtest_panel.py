"""Panneau « Test d'identification à quatre » de l'onglet Voix de l'équipe."""
import os

import pytest
from streamlit.testing.v1 import AppTest

from noise_detect import config as C
from noise_detect import speakers as sp
from noise_detect import speakers_gmm as sg

APP = os.path.join(os.path.dirname(__file__), "..", "app.py")


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(sg, "PROFILE_DIR", str(tmp_path))
    monkeypatch.setattr(sp, "PROFILE_DIR", str(tmp_path))
    monkeypatch.setattr(C, "SPEAKERS", ["Ana", "Bea"])


def _trial(true, ana, bea):
    return {"true": true, "scores": {"Ana": ana, "Bea": bea}, "forced": None}


def test_panel_shows_results_and_suggested_threshold(isolated):
    at = AppTest.from_file(APP, default_timeout=20)
    at.session_state["idtest"] = {
        "steps": [{"true": "Ana", "txt": "Ana parle"}, {"true": "Bea", "txt": "Bea parle"}],
        "trials": [_trial("Ana", 1.0, -1.0), _trial("Ana", 0.8, -0.6),
                   _trial("Bea", -1.2, 0.9), _trial("Bea", -0.7, 0.7),
                   _trial("Inconnu", -2.0, -2.5)],
        "i": 2, "thr0": 0.1, "engine": "gmm", "last": "",
    }
    at.run()
    assert not at.exception
    assert len(at.dataframe) >= 2
    assert any("Seuil conseillé" in i.value for i in at.info)
    assert any(b.label.startswith("✅ Appliquer le seuil") for b in at.button)


def test_panel_start_form_needs_voices_first(isolated):
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    assert any("Pas encore de voix enregistrée" in w.value for w in at.warning)