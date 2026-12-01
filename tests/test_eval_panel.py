"""Onglet « Évaluation » : formulaire, résultats et seuil conseillé."""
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


def _trial(true, ana, bea, condition="C1", human=""):
    return {"true": true, "scores": {"Ana": ana, "Bea": bea}, "condition": condition,
            "forced": None, "human": human, "duree": 4.0, "langue": "fr",
            "distance": 0.5, "db": 60.0}


def test_eval_panel_shows_dashboard_tables_and_threshold(isolated):
    at = AppTest.from_file(APP, default_timeout=20)
    at.session_state["evalrun"] = {
        "steps": [], "i": 0, "thr0": 0.1, "engine": "gmm", "last": "",
        "blind": False, "human": True,
        "trials": [
            _trial("Ana", 1.0, -1.0, human="Ana"),
            _trial("Ana", 0.8, -0.6, condition="C2", human="Ana"),
            _trial("Bea", -1.2, 0.9, human="Ana"),
            _trial("Bea", -0.7, 0.7, condition="C2", human="Bea"),
            _trial("Inconnu", -2.0, -2.5, condition="C8", human="Inconnu"),
        ],
        "meta": {"present": ["Ana", "Bea"], "codes": ["C1", "C2", "C8"],
                 "per_person": 2, "blind": False, "human": True, "engine": "gmm"},
    }
    at.run()
    assert not at.exception
    md = " ".join(m.value for m in at.markdown)
    assert 'class="evalhero"' in md and "Matrice de confusion" in md
    assert "Machine vs humain" in md
    assert len(at.dataframe) >= 2
    assert any("Seuil conseillé" in i.value for i in at.info)
    assert any(b.label.startswith("✅ Appliquer le seuil") for b in at.button)


def test_eval_panel_setup_warns_when_voices_are_missing(isolated):
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    assert any("Pas encore de voix enregistrée" in w.value for w in at.warning)
    assert any("Démarrer l'évaluation" in b.label for b in at.button)
