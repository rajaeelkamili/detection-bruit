"""API : réglages réellement appliqués, jeton d'API, état de santé."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from backend.core import settings
from noise_detect import config as C


def test_patch_silence_db_reaches_the_engine(client, monkeypatch):
    """Avant, PATCH /api/config changeait une copie : le moteur gardait l'ancien seuil."""
    monkeypatch.setattr(C, "SILENCE_DB", C.SILENCE_DB)    # restauré après le test
    res = client.patch("/api/config", json={"silence_db": 51.5})
    assert res.status_code == 200
    assert C.SILENCE_DB == 51.5                            # valeur lue par pipeline.py
    assert client.get("/api/config").json()["silence_db"] == 51.5


def test_health_reports_models_and_session(client):
    data = client.get("/health").json()
    assert data["status"] == "online"
    assert data["models"] in ("not_loaded", "loading", "ready", "error")
    assert "session" in data


@pytest.fixture
def token_client(monkeypatch):
    """Application recréée avec un jeton (le middleware est ajouté à l'import de main)."""
    import importlib
    import backend.main as main
    monkeypatch.setattr(settings, "API_TOKEN", "secret-test")
    app = importlib.reload(main).app
    with TestClient(app) as c:
        yield c
    monkeypatch.setattr(settings, "API_TOKEN", None)
    importlib.reload(main)


def test_token_protects_http(token_client):
    assert token_client.get("/api/config").status_code == 401
    assert token_client.get("/api/config", headers={"x-api-token": "secret-test"}).status_code == 200
    assert token_client.get("/api/config?token=secret-test").status_code == 200   # liens d'export
    assert token_client.get("/health").status_code == 200                       # public


def test_token_does_not_block_cors_preflight(token_client):
    res = token_client.options("/api/config", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "x-api-token,content-type",
    })
    assert res.status_code == 200


@pytest.mark.parametrize("path", ["/ws/dashboard", "/ws/audio"])
def test_token_protects_websockets(token_client, path):
    """Avant, les WebSockets restaient ouverts à tous même avec le jeton activé."""
    with pytest.raises(WebSocketDisconnect):
        with token_client.websocket_connect(path) as ws:
            ws.receive_text()
    with token_client.websocket_connect(f"{path}?token=secret-test"):
        pass
