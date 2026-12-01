import os
import time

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


def test_app_loads_with_four_tabs_and_runs_the_demo(isolated):
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception and len(at.tabs) == 4
    at.sidebar.button[0].click().run()
    time.sleep(2)
    at.run()
    md = " ".join(m.value for m in at.markdown)
    assert not at.exception and 'class="hero"' in md and "Ana" in md
    at.session_state["stop"].set()          # coupe le vrai thread micro lancé par « Démarrer »


def test_adding_a_person_from_the_interface_updates_the_team(isolated):
    at = AppTest.from_file(APP, default_timeout=20).run()
    at.text_input(key="new_name").set_value("Chaimae")
    [b for b in at.button if "Ajouter" in b.label][0].click().run()
    assert not at.exception and "Chaimae" in C.SPEAKERS
    md = " ".join(m.value for m in at.markdown)
    assert "Chaimae" in md                                   # la carte de la nouvelle personne apparaît


def test_adding_an_invalid_name_shows_an_error(isolated):
    at = AppTest.from_file(APP, default_timeout=20).run()
    at.text_input(key="new_name").set_value("Inconnu")
    [b for b in at.button if "Ajouter" in b.label][0].click().run()
    assert len(at.error) == 1 and C.SPEAKERS == ["Ana", "Bea"]
