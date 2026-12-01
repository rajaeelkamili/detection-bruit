"""Router session — démarrage, arrêt, snapshot, historique."""
from __future__ import annotations

import json
import os
import re

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from backend.core import settings

from backend.models.schemas import OkResponse, SessionSnapshot, Utterance
from backend.services.session_manager import manager

router = APIRouter(prefix="/api/session", tags=["session"])

MAX_WAV_BYTES = 200_000_000          # ~1 h 40 de WAV 16 kHz mono 16 bits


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
    """Analyse un fichier WAV avec le vrai moteur (Whisper + identification des voix).

    Les résultats arrivent sur /ws/dashboard comme pour le micro ; la séance s'arrête
    d'elle-même à la fin du fichier et est enregistrée dans sessions/."""
    if not file.filename or not file.filename.lower().endswith(".wav"):
        raise HTTPException(400, "Le fichier doit être au format WAV")

    wav_bytes = await file.read()
    if len(wav_bytes) < 44:  # en-tête WAV minimal
        raise HTTPException(400, "Fichier WAV trop court ou vide")
    if len(wav_bytes) > MAX_WAV_BYTES:
        raise HTTPException(413, f"Fichier trop volumineux (maximum {MAX_WAV_BYTES // 1_000_000} Mo)")

    try:
        msg = manager.process_wav_file(wav_bytes)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return OkResponse(message=msg)


# --- Séances enregistrées (dossier sessions/) -----------------------------------

_SAVED_NAME = re.compile(r"^seance_\d{8}_\d{6}\.json$")


@router.get("/saved")
async def list_saved_sessions():
    """Liste des séances enregistrées (les plus récentes d'abord)."""
    folder = settings.SESSIONS_DIR
    if not os.path.isdir(folder):
        return []
    out = []
    for name in sorted(os.listdir(folder), reverse=True):
        if _SAVED_NAME.match(name):
            path = os.path.join(folder, name)
            out.append({"name": name, "size": os.path.getsize(path), "modified": os.path.getmtime(path)})
    return out


@router.get("/saved/{name}")
async def get_saved_session(name: str):
    """Contenu d'une séance enregistrée."""
    if not _SAVED_NAME.match(name):                    # pas de chemin arbitraire (../)
        raise HTTPException(400, "Nom de séance invalide")
    path = os.path.join(settings.SESSIONS_DIR, name)
    if not os.path.isfile(path):
        raise HTTPException(404, "Séance introuvable")
    with open(path, encoding="utf-8") as f:
        return json.load(f)
