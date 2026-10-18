"""Tests pour les statistiques par durée et l'export CSV du Tracker."""
import io
import csv
import pytest
from noise_detect.stats import Tracker

SPEAKERS = ["Alice", "Bob"]


def make_tracker(*phrases):
    """Crée un Tracker et y ajoute les phrases données.
    Chaque phrase est un tuple (speaker, db, label, dur).
    """
    t = Tracker(SPEAKERS)
    for speaker, db, label, dur in phrases:
        t.add(speaker, db, label, text="test", lang="fr", dur=dur)
    return t


# --- cas 1 : fonctionnement normal ---
def test_duree_normale():
    t = make_tracker(
        ("Alice", 60.0, "information", 4.0),
        ("Alice", 65.0, "bruit",       1.0),
    )
    snap, _ = t.snapshot()
    s = snap["Alice"]
    # durée totale = 5 s
    assert s["duree_s"] == pytest.approx(5.0)
    # % par durée : info = 4/5 = 80 %, bruit = 1/5 = 20 %
    assert s["info_dur_pct"]  == pytest.approx(80.0)
    assert s["bruit_dur_pct"] == pytest.approx(20.0)
    # % par phrases (comportement existant) : 1 info / 2 phrases = 50 %
    assert s["info_pct"]  == pytest.approx(50.0)
    assert s["noise_pct"] == pytest.approx(50.0)


# --- cas 2 : aucune phrase → pas de division par zéro ---
def test_aucune_phrase():
    t = Tracker(SPEAKERS)
    snap, _ = t.snapshot()
    for name in SPEAKERS + ["Inconnu"]:
        s = snap[name]
        assert s["duree_s"]       == 0.0
        assert s["info_dur_pct"]  == 0.0
        assert s["bruit_dur_pct"] == 0.0
        assert s["info_pct"]      == 0.0
        assert s["noise_pct"]     == 0.0


# --- cas 3 : une phrase longue + une courte → % par durée ≠ % par phrases ---
def test_duree_differe_de_phrases():
    t = make_tracker(
        ("Bob", 70.0, "information", 9.0),   # longue phrase info
        ("Bob", 55.0, "bruit",       1.0),   # courte phrase bruit
    )
    snap, _ = t.snapshot()
    s = snap["Bob"]
    # par phrases : 50 % info, 50 % bruit
    assert s["info_pct"]  == pytest.approx(50.0)
    assert s["noise_pct"] == pytest.approx(50.0)
    # par durée : 90 % info, 10 % bruit
    assert s["info_dur_pct"]  == pytest.approx(90.0)
    assert s["bruit_dur_pct"] == pytest.approx(10.0)
    # les deux mesures doivent être différentes
    assert s["info_pct"] != s["info_dur_pct"]


# --- cas 4 : contenu du CSV exporté ---
def test_export_csv():
    t = make_tracker(
        ("Alice", 72.5, "information", 3.0),
        ("Bob",   58.0, "bruit",       1.5),
    )
    raw = t.to_csv()
    # décodage utf-8-sig (BOM Excel)
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    assert len(rows) == 2
    # colonnes obligatoires présentes
    for col in ("heure", "personne", "niveau_db", "categorie", "duree_s", "transcription"):
        assert col in rows[0], f"colonne manquante : {col}"
    # vérification des valeurs
    personnes = {r["personne"] for r in rows}
    assert personnes == {"Alice", "Bob"}
    categories = {r["categorie"] for r in rows}
    assert categories == {"information", "bruit"}
