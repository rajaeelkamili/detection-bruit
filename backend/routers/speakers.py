"""Router locuteurs — CRUD, enrôlement vocal, test rapide."""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from backend.models.schemas import (
    EnrollResult,
    OkResponse,
    QuickTestResult,
    SpeakerProfile,
)
from backend.services import speaker_service

router = APIRouter(prefix="/api/speakers", tags=["speakers"])

# Pool dédié pour les opérations lourdes (enrôlement, test)
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="speaker")


class AddSpeakerRequest(BaseModel):
    name: str


@router.get("", response_model=list[SpeakerProfile])
async def list_speakers():
    """Liste des personnes avec leur profil vocal."""
    return speaker_service.list_speakers()


@router.post("", response_model=OkResponse, status_code=201)
async def add_speaker(body: AddSpeakerRequest):
    """Ajoute une personne."""
    try:
        name = speaker_service.add_speaker(body.name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return OkResponse(message=f"{name} ajoutée")


@router.delete("/{name}", response_model=OkResponse)
async def delete_speaker(name: str):
    """Supprime une personne et son profil."""
    from backend.core import settings
    if name not in settings.SPEAKERS:
        raise HTTPException(404, f"Personne inconnue : {name}")
    speaker_service.remove_speaker(name)
    return OkResponse(message=f"{name} supprimée")


@router.get("/{name}/profile", response_model=SpeakerProfile)
async def get_profile(name: str):
    """Information sur le profil vocal d'une personne."""
    profile = speaker_service.get_profile(name)
    if profile is None:
        raise HTTPException(404, f"Personne inconnue : {name}")
    return profile


@router.post("/{name}/enroll", response_model=EnrollResult)
async def enroll_speaker(name: str, file: UploadFile = File(...)):
    """Enregistre le profil vocal à partir d'un fichier WAV (multipart).

    Le navigateur enregistre N secondes de voix, les encode en WAV, puis
    les envoie ici en POST multipart. Le traitement lourd (extraction
    d'empreinte) se fait hors de la boucle asyncio.
    """
    from backend.core import settings
    if name not in settings.SPEAKERS:
        raise HTTPException(404, f"Personne inconnue : {name}")

    wav_bytes = await file.read()
    if len(wav_bytes) < 44:
        raise HTTPException(400, "Fichier WAV trop court ou vide")

    loop = asyncio.get_event_loop()
    try:
        result = await loop.run_in_executor(
            _pool, speaker_service.enroll_from_wav, name, wav_bytes
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Erreur enrôlement : {e}")
    return result


@router.post("/quick-test", response_model=QuickTestResult)
async def quick_test(file: UploadFile = File(...)):
    """Test rapide « Qui parle ? » à partir d'un fichier WAV (multipart).

    Le navigateur enregistre ~4 s de voix et les envoie ici.
    """
    wav_bytes = await file.read()
    if len(wav_bytes) < 44:
        raise HTTPException(400, "Fichier WAV trop court ou vide")

    loop = asyncio.get_event_loop()
    try:
        result = await loop.run_in_executor(
            _pool, speaker_service.quick_test_from_wav, wav_bytes
        )
    except RuntimeError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Erreur test rapide : {e}")
    return result

