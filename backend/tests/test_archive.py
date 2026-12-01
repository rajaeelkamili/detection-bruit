"""Tests du service d'archives et du router /api/archive."""
from __future__ import annotations

import json
import os
import time

import pytest

from backend.core import settings
from backend.services import archive_service as A


def _utterance(speaker: str, label: str, t: float, dur: float, db: float, text: str = "phrase"):
    return {
        "id": f"u-{speaker}-{int(t)}-{label}",
        "t": t,
        "personne": speaker,
        "dB": db,
        "type": label,
        "texte": text,
        "dur": dur,
        "langue": "fr",
        "note": "",
    }


def _make_session(path: str, started: float, rows: list[dict], speakers: dict | None = None):
    data = {
        "mode": "mic",
        "started_at": started,
        "ended_at": started + 300,
        "dropped": 0,
        "speakers": speakers or {},
        "history": rows,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


@pytest.fixture
def sessions_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "SESSIONS_DIR", str(tmp_path))
    return tmp_path


def _two_sessions(folder):
    t0 = time.mktime(time.strptime("2026-05-01 10:00:00", "%Y-%m-%d %H:%M:%S"))
    first = os.path.join(folder, "seance_20260501_100000.json")
    _make_session(first, t0, [
        _utterance("Rajae", "information", t0 + 10, 4.0, 62),
        _utterance("Rajae", "information", t0 + 20, 3.0, 64),
        _utterance("Houda", "bavardage", t0 + 30, 3.0, 58),
        _utterance("Safaa", "bruit", t0 + 40, 1.0, 82),
    ])

    t1 = t0 + 86400
    second = os.path.join(folder, "seance_20260502_100000.json")
    _make_session(second, t1, [
        _utterance("Rajae", "information", t1 + 5, 2.0, 60),
        _utterance("Houda", "information", t1 + 15, 5.0, 61),
        _utterance("Houda", "information", t1 + 25, 4.0, 63),
        _utterance("Ibtissam", "bavardage", t1 + 35, 2.0, 57),
    ])
    return first, second


def test_list_sessions_is_sorted_and_summarised(sessions_dir):
    _two_sessions(sessions_dir)
    out = A.list_sessions()
    assert [s["name"] for s in out] == [
        "seance_20260502_100000.json",
        "seance_20260501_100000.json",
    ]
    latest = out[0]
    assert latest["n_utterances"] == 4
    assert latest["n_speakers"] == 3
    assert latest["info_pct"] == 75.0
    assert latest["noise_pct"] == 0.0
    assert latest["top_speaker"] == "Houda"
    assert latest["max_share_pct"] == pytest.approx(69.2, abs=0.2)


def test_load_session_normalises_raw_tracker_rows(sessions_dir):
    first, _ = _two_sessions(sessions_dir)
    s = A.load_session(os.path.basename(first))
    assert s["name"] == os.path.basename(first)
    assert s["history"][0]["speaker"] == "Rajae"
    assert s["history"][0]["db_level"] == 62.0
    assert s["speakers"]["Rajae"]["n_utterances"] == 2
    assert s["speakers"]["Rajae"]["total_duration_s"] == 7.0
    assert s["totals"]["n_utterances"] == 4
    assert s["totals"]["duration_s"] == 300.0
    assert len(s["timeline"]) == 4
    assert s["timeline"][0]["start_s"] == 10.0
    assert s["timeline"][-1]["label"] == "bruit"


def test_recommendations_flag_monopoly_and_noise(sessions_dir):
    first, _ = _two_sessions(sessions_dir)
    s = A.load_session(os.path.basename(first))
    titles = " ".join(r["title"] for r in s["recommendations"])
    assert "Monopole" in titles
    assert any(r["severity"] in {"high", "medium"} for r in s["recommendations"])


def test_compare_sessions_reports_deltas(sessions_dir):
    first, second = _two_sessions(sessions_dir)
    cmp = A.compare_sessions(os.path.basename(first), os.path.basename(second))
    assert cmp["first"]["name"] == os.path.basename(first)
    assert cmp["metrics"]["info_pct"]["delta"] == 25.0
    assert cmp["metrics"]["noise_pct"]["delta"] == -25.0
    assert cmp["speakers"]["Houda"]["second_duration_s"] == 9.0
    assert cmp["speakers"]["Houda"]["delta_share_pct"] > 0
    assert any("bruit" in v.lower() for v in cmp["verdict"])


def test_trends_return_chronological_points(sessions_dir):
    _two_sessions(sessions_dir)
    points = A.session_trends()
    assert len(points) == 2
    assert points[0]["started_at"] < points[1]["started_at"]
    assert points[0]["info_pct"] == 50.0
    assert points[1]["info_pct"] == 75.0


def test_invalid_names_are_rejected(sessions_dir):
    with pytest.raises(ValueError):
        A.load_session("../secret.json")
    with pytest.raises(ValueError):
        A.load_session("seance_20260501_100000.txt")


def test_delete_session(sessions_dir):
    first, _ = _two_sessions(sessions_dir)
    assert A.delete_session(os.path.basename(first)) is True
    assert not os.path.exists(first)
    assert A.delete_session(os.path.basename(first)) is False


def test_archive_api_endpoints(client, sessions_dir):
    first, second = _two_sessions(sessions_dir)
    name1, name2 = os.path.basename(first), os.path.basename(second)

    r = client.get("/api/archive/sessions")
    assert r.status_code == 200 and len(r.json()) == 2

    r = client.get(f"/api/archive/sessions/{name1}")
    assert r.status_code == 200 and r.json()["totals"]["n_utterances"] == 4

    r = client.get("/api/archive/compare", params={"first": name1, "second": name2})
    assert r.status_code == 200 and "metrics" in r.json()

    r = client.get("/api/archive/compare", params={"first": name1, "second": name1})
    assert r.status_code == 400

    r = client.get("/api/archive/trends")
    assert r.status_code == 200 and len(r.json()) == 2

    r = client.delete(f"/api/archive/sessions/{name1}")
    assert r.status_code == 200 and r.json()["ok"] is True

    r = client.get(f"/api/archive/sessions/{name1}")
    assert r.status_code == 404

    r = client.get("/api/archive/sessions/..%2Fsecret.json")
    assert r.status_code in (400, 404)
