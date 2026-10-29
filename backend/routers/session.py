"""Router session — démarrage, arrêt, snapshot, historique."""
from __future__ import annotations

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from backend.models.schemas import OkResponse, SessionSnapshot, Utterance
from backend.services.session_manager import manager

router = APIRouter(prefix="/api/session", tags=["session"])


class StartRequest(BaseModel):
    mode: str = "mic"  # "mic" ou "demo"


class HistoryResponse(BaseModel):
    history: list[Utterance]
    total: int


@router.post("/start", response_model=OkResponse)
async def start_session(body: StartRequest):
    """Démarre une session d'écoute (mode mic ou demo)."""
    if body.mode not in ("mic", "demo"):
        raise HTTPException(400, f"Mode invalide : {body.mode}")
    msg = manager.start(body.mode)
    return OkResponse(message=msg)


@router.post("/stop", response_model=OkResponse)
async def stop_session():
    """Arrête la session en cours."""
    msg = manager.stop()
    return OkResponse(message=msg)


@router.get("/snapshot", response_model=SessionSnapshot)
async def get_snapshot():
    """Retourne le snapshot courant de la session."""
    return manager.get_snapshot()


@router.get("/history", response_model=HistoryResponse)
async def get_history():
    """Retourne l'historique complet des phrases analysées."""
    snapshot = manager.get_snapshot()
    return HistoryResponse(history=snapshot.history, total=len(snapshot.history))


@router.post("/demo-wav", response_model=OkResponse)
async def upload_demo_wav(file: UploadFile = File(...)):
    """Mode démo : upload un fichier WAV pour le traiter comme du streaming."""
    if not file.filename or not file.filename.lower().endswith(".wav"):
        raise HTTPException(400, "Le fichier doit être au format WAV")

    wav_bytes = await file.read()
    if len(wav_bytes) < 44:  # en-tête WAV minimal
        raise HTTPException(400, "Fichier WAV trop court ou vide")

    # Démarrer une session si nécessaire
    if not manager.is_running:
        manager.start("demo")

    msg = manager.process_wav_file(wav_bytes)
    return OkResponse(message=msg)

