"""Router LLM et Insights — analyse de la séance et résumés IA."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.models.schemas import InsightsResult, LlmRequest, LlmResponse
from backend.services.session_manager import manager
from backend.services import insights_service, llm_service

router = APIRouter(tags=["insights & llm"])


@router.get("/api/insights", response_model=InsightsResult)
async def get_insights():
    """Analyse automatique hors ligne de la séance (sujet, mots-clés, ambiance)."""
    tracker = manager.tracker
    history = tracker.history_copy() if tracker is not None else []
    return insights_service.analyze_session(history)


@router.post("/api/llm/summarize", response_model=LlmResponse)
async def summarize_session(body: LlmRequest):
    """Génère un résumé rédigé par un LLM (Groq, Gemini, Anthropic)."""
    tracker = manager.tracker
    history = tracker.history_copy() if tracker is not None else []
    if not history:
        raise HTTPException(status_code=400, detail="Rien à résumer : l'historique est vide")

    try:
        response = llm_service.summarize(history, provider=body.provider)
        return response
    except RuntimeError as e:
        msg = str(e)
        if "clé" in msg.lower() or "aucune" in msg.lower():
            raise HTTPException(status_code=503, detail=msg)
        raise HTTPException(status_code=502, detail=msg)

