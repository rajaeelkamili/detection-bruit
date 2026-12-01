"""Router export — téléchargement CSV et Markdown."""
from __future__ import annotations

import json
import logging
import os
import re
import time

from fastapi import APIRouter, HTTPException, Response

from backend.services.session_manager import manager
from backend.services import insights_service

router = APIRouter(prefix="/api/export", tags=["export"])
logger = logging.getLogger("soundscope.export")
_SAVED_NAME = re.compile(r"^seance_\d{8}_\d{6}\.json$")


@router.get("/csv")
async def export_csv():
    """Télécharge le rapport complet de la séance au format CSV."""
    tracker = manager.tracker
    if tracker is not None:
        csv_bytes = tracker.to_csv()
    else:
        from noise_detect.stats import Tracker
        from backend.core import settings
        # Tracker vide avec en-têtes
        empty_tracker = Tracker(settings.SPEAKERS)
        csv_bytes = empty_tracker.to_csv()

    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="rapport_seance.csv"',
            "Content-Type": "text/csv; charset=utf-8-sig",
        },
    )


@router.get("/markdown")
async def export_markdown():
    """Télécharge le résumé de la séance au format Markdown."""
    tracker = manager.tracker
    history = tracker.history_copy() if tracker is not None else []
    md_text = insights_service.generate_markdown(history)

    return Response(
        content=md_text.encode("utf-8"),
        media_type="text/markdown",
        headers={
            "Content-Disposition": 'attachment; filename="resume_seance.md"',
            "Content-Type": "text/markdown; charset=utf-8",
        },
    )



def _ai_summary(history: list[dict]) -> tuple[str | None, str]:
    """(résumé IA, message si absent). Jamais bloquant : sans clé ou en cas d'erreur,
    le rapport est quand même produit, avec une phrase d'explication."""
    from backend.services import llm_service
    if not llm_service.is_available():
        return None, ("Résumé IA non disponible : aucune clé définie (GROQ_API_KEY, GEMINI_API_KEY "
                      "ou ANTHROPIC_API_KEY) au lancement du backend.")
    try:
        return llm_service.summarize(history).text, ""
    except Exception as e:                              # réseau, quota, clé refusée...
        logger.warning("Résumé IA impossible pour le PDF : %s", e)
        return None, f"Résumé IA impossible pour le moment ({type(e).__name__})."


@router.get("/pdf")
def export_pdf(ai: bool = True, session: str | None = None):
    """Télécharge le rapport PDF de la séance : chiffres clés, statistiques par personne,
    graphiques (temps de parole, niveau sonore), résumé IA et transcription.

    - `ai=false` : sans résumé IA (plus rapide, aucun appel en ligne) ;
    - `session=seance_AAAAMMJJ_HHMMSS.json` : rapport d'une séance enregistrée au lieu de
      la séance en cours.
    Fonction synchrone : FastAPI l'exécute dans un thread, l'appel au LLM ne bloque pas le serveur."""
    from backend.core import settings
    from backend.services.report_pdf import build_pdf

    if session:
        if not _SAVED_NAME.match(session):
            raise HTTPException(400, "Nom de séance invalide")
        path = os.path.join(settings.SESSIONS_DIR, session)
        if not os.path.isfile(path):
            raise HTTPException(404, "Séance introuvable")
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        history = saved.get("history", [])
        meta = {k: saved.get(k) for k in ("mode", "started_at", "ended_at")}
        stamp = session[len("seance_"):-len(".json")]
    else:
        tracker = manager.tracker
        history = tracker.history_copy() if tracker is not None else []
        meta = {"mode": manager._mode, "started_at": manager._started_at}
        stamp = time.strftime("%Y%m%d_%H%M%S")

    ai_text, ai_note = (None, "Résumé IA non demandé.")
    if ai and history:
        ai_text, ai_note = _ai_summary(history)

    pdf = build_pdf(history, app_name=settings.APP_NAME, meta=meta, ai_summary=ai_text,
                    ai_note=ai_note, silence_db=settings.SILENCE_DB)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rapport_seance_{stamp}.pdf"'},
    )
