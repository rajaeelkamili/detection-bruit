"""Router archive — historique, détail et comparaison des séances enregistrées."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.services import archive_service

router = APIRouter(prefix="/api/archive", tags=["archive"])


@router.get("/sessions")
async def list_sessions():
    """Résumés des séances sauvegardées, les plus récentes d'abord."""
    return archive_service.list_sessions()


@router.get("/sessions/{name}")
async def get_session(name: str):
    """Séance complète normalisée (phrases, statistiques, timeline, conseils)."""
    try:
        return archive_service.load_session(name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Séance introuvable")


@router.get("/compare")
async def compare(
    first: str = Query(..., description="Première séance (nom de fichier)"),
    second: str = Query(..., description="Seconde séance (nom de fichier)"),
):
    """Comparaison locuteur par locuteur et indicateur par indicateur."""
    if first == second:
        raise HTTPException(400, "Choisissez deux séances différentes")
    try:
        return archive_service.compare_sessions(first, second)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Séance introuvable")


@router.get("/trends")
async def trends(limit: int = Query(30, ge=1, le=200)):
    """Évolution des indicateurs au fil des séances."""
    return archive_service.session_trends(limit)


@router.delete("/sessions/{name}")
async def delete_session(name: str):
    """Supprime une séance enregistrée (confidentialité / nettoyage)."""
    try:
        removed = archive_service.delete_session(name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not removed:
        raise HTTPException(404, "Séance introuvable")
    return {"ok": True, "message": f"Séance {name} supprimée"}
