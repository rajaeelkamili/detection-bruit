"""Tests des endpoints REST FastAPI."""
from __future__ import annotations

import io


def test_root_health(client):
    """Vérification du endpoint de santé /."""
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "online"
    assert "app" in data


def test_get_and_patch_config(client):
    """Lecture et mise à jour partielle de la configuration."""
    res = client.get("/api/config")
    assert res.status_code == 200
    config = res.json()
    assert "silence_db" in config
    assert "speakers" in config
    assert isinstance(config["speakers"], list)

    # Patch topic_text
    patch_res = client.patch("/api/config", json={"topic_text": "IoT ESP32 test", "use_lexicon": False})
    assert patch_res.status_code == 200
    assert patch_res.json()["ok"] is True

    # Vérification
    res_after = client.get("/api/config")
    assert res_after.status_code == 200
    assert res_after.json()["use_lexicon"] is False


def test_speakers_crud(client):
    """Test du CRUD locuteurs."""
    # Liste initiale
    res = client.get("/api/speakers")
    assert res.status_code == 200
    speakers = res.json()
    assert isinstance(speakers, list)

    test_name = "TesteurTemp"
    # Ajout
    add_res = client.post("/api/speakers", json={"name": test_name})
    assert add_res.status_code in (201, 400)  # 400 si existe déjà

    # Profil
    prof_res = client.get(f"/api/speakers/{test_name}/profile")
    if prof_res.status_code == 200:
        assert prof_res.json()["name"] == test_name

    # Suppression
    del_res = client.delete(f"/api/speakers/{test_name}")
    assert del_res.status_code in (200, 404)


def test_session_lifecycle(client, clean_session):
    """Test du démarrage, snapshot et arrêt de session."""
    # Démarrage en mode démo
    res = client.post("/api/session/start", json={"mode": "demo"})
    assert res.status_code == 200
    assert res.json()["ok"] is True

    # Snapshot
    snap_res = client.get("/api/session/snapshot")
    assert snap_res.status_code == 200
    snap = snap_res.json()
    assert snap["status"] in ("running", "idle")
    assert "speakers" in snap

    # Historique
    hist_res = client.get("/api/session/history")
    assert hist_res.status_code == 200
    assert "history" in hist_res.json()

    # Arrêt
    stop_res = client.post("/api/session/stop")
    assert stop_res.status_code == 200
    assert stop_res.json()["ok"] is True


def test_export_endpoints(client):
    """Test des exports CSV et Markdown."""
    csv_res = client.get("/api/export/csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]

    md_res = client.get("/api/export/markdown")
    assert md_res.status_code == 200
    assert "text/markdown" in md_res.headers["content-type"]


def test_insights_endpoint(client):
    """Test de l'analyse automatique de séance."""
    res = client.get("/api/insights")
    assert res.status_code == 200
    data = res.json()
    assert "topic" in data
    assert "keywords" in data
    assert "atmosphere" in data

