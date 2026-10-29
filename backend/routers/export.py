"""Router export — téléchargement CSV et Markdown."""
from __future__ import annotations

from fastapi import APIRouter, Response

from backend.services.session_manager import manager
from backend.services import insights_service

router = APIRouter(prefix="/api/export", tags=["export"])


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

