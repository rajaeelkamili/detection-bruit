"""Rapport PDF de fin de séance."""
from __future__ import annotations

import json
import time

import pytest

from backend.services.report_pdf import _visual_rtl, build_pdf, person_stats


def _history(n=30):
    t0 = time.time() - 600
    kinds = ["information", "bavardage", "bruit", "information", "cri"]
    people = ["Rajae", "Houda", "Ibtissam", "Safaa", "Inconnu"]
    return [{"id": str(i), "t": t0 + 20 * i, "personne": people[i % 5], "dB": 50 + i % 40,
             "type": kinds[i % 5], "texte": f"Le relais commande la lampe {i} & <ESP32>",
             "dur": 2.0, "langue": "fr", "note": ""} for i in range(n)]


def _pages(pdf: bytes) -> int:
    return pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages")


def test_full_report_is_a_valid_multipage_pdf():
    pdf = build_pdf(_history(), meta={"mode": "mic"}, ai_summary="**Synthèse** : séance studieuse.\n- point 1",
                    silence_db=43)
    assert pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF")
    assert _pages(pdf) >= 2                       # rapport + annexe de transcription


@pytest.mark.parametrize("history", [[], _history(1)])
def test_empty_or_tiny_session_still_gives_a_pdf(history):
    assert build_pdf(history, ai_note="Résumé IA non disponible").startswith(b"%PDF")


def test_emoji_arabic_and_markup_do_not_break_the_report():
    h = _history(6)
    h[0]["texte"] = "هذا مثال بسيط للتجربة"
    h[1]["texte"] = "📘 <b>pas du HTML</b> & co"
    h[2]["personne"] = "Ibtissam & co"
    assert build_pdf(h, ai_summary="<script>x</script> 💬").startswith(b"%PDF")


def test_arabic_is_put_in_visual_order_and_latin_untouched():
    assert _visual_rtl("bonjour à tous") == "bonjour à tous"
    out = _visual_rtl("مثال")
    assert out != "مثال" and set(out) <= set("مثال") | set("ﻣﺜﺎﻝﻢﺜﺎل")   # ordre inversé (ou formes liées)


def test_person_stats_durations_and_order():
    s = person_stats(_history(10))
    assert list(s)[-1] == "Inconnu"
    rajae = s["Rajae"]
    assert rajae["n"] == 2 and rajae["total_s"] == 4.0
    assert abs(rajae["info_pct"] + rajae["bav_pct"] + 100 * rajae["autres_s"] / rajae["total_s"] - 100) < 1e-6


# --- Route /api/export/pdf ---------------------------------------------------------

def test_pdf_endpoint_without_ai(client, clean_session):
    res = client.get("/api/export/pdf?ai=false")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert "rapport_seance_" in res.headers["content-disposition"]
    assert res.content.startswith(b"%PDF")


def test_pdf_endpoint_without_llm_key_still_works(client, clean_session, monkeypatch):
    from backend.services import llm_service
    from noise_detect.stats import Tracker
    monkeypatch.setattr(llm_service, "is_available", lambda: False)
    clean_session._tracker = Tracker(["Rajae"])
    clean_session._tracker.add("Rajae", 60.0, "information", "bonjour", "fr", dur=1.0)
    res = client.get("/api/export/pdf")
    assert res.status_code == 200 and res.content.startswith(b"%PDF")


def test_pdf_of_a_saved_session(client, tmp_path, monkeypatch):
    from backend.core import settings
    monkeypatch.setattr(settings, "SESSIONS_DIR", str(tmp_path))
    name = "seance_20261201_101500.json"
    (tmp_path / name).write_text(json.dumps({"mode": "file", "started_at": time.time() - 60,
                                             "ended_at": time.time(), "history": _history(5)}),
                                 encoding="utf-8")
    res = client.get(f"/api/export/pdf?ai=false&session={name}")
    assert res.status_code == 200 and res.content.startswith(b"%PDF")
    assert "20261201_101500" in res.headers["content-disposition"]
    assert client.get("/api/export/pdf?session=../../etc/passwd").status_code == 400
    assert client.get("/api/export/pdf?session=seance_20990101_000000.json").status_code == 404
