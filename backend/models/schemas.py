"""Schémas Pydantic — contrat de données entre le backend FastAPI et le frontend React.

Chaque modèle correspond à un objet échangé par REST ou WebSocket.
Les champs sont commentés pour faciliter la génération des types TypeScript.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
#  Énumérations
# ---------------------------------------------------------------------------

class UtteranceLabel(str, Enum):
    """Catégorie attribuée à une phrase par le pipeline (classify + relevance)."""
    information = "information"
    bavardage = "bavardage"
    bruit = "bruit"
    cri = "cri"


class SessionStatus(str, Enum):
    """État courant de la session d'écoute."""
    idle = "idle"
    loading = "loading"         # chargement des modèles
    running = "running"
    stopped = "stopped"
    error = "error"


class SessionMode(str, Enum):
    """Source audio de la session."""
    mic = "mic"                 # micro du navigateur via WebSocket
    demo = "demo"               # fichier WAV ou données simulées


class SpeakerBackend(str, Enum):
    """Moteur d'identification vocale."""
    resemblyzer = "resemblyzer"
    gmm = "gmm"


# ---------------------------------------------------------------------------
#  Utterance — une phrase analysée
# ---------------------------------------------------------------------------

class Utterance(BaseModel):
    """Résultat d'analyse d'un segment audio (une « phrase »)."""
    id: str = Field(..., description="Identifiant unique (UUID court)")
    timestamp: float = Field(..., description="Instant UNIX (time.time()) de l'analyse")
    speaker: str = Field(..., description="Nom du locuteur ou 'Inconnu'")
    db_level: float = Field(..., description="Niveau estimé en dB (0–120)")
    duration_s: float = Field(0.0, description="Durée du segment audio en secondes")
    transcript: str = Field("", description="Texte transcrit par Whisper")
    label: UtteranceLabel = Field(..., description="Catégorie : information, bavardage, bruit, cri")
    language: str = Field("?", description="Langue détectée (code ISO 639-1)")
    note: str = Field("", description="Termes du cours trouvés (justification de la pertinence)")


# ---------------------------------------------------------------------------
#  Locuteurs — profils vocaux
# ---------------------------------------------------------------------------

class SpeakerProfile(BaseModel):
    """Informations sur le profil vocal d'une personne."""
    name: str
    enrolled: bool = Field(False, description="True si une empreinte vocale existe")
    backend: SpeakerBackend | None = Field(None, description="Moteur utilisé pour l'empreinte")
    enrolled_at: datetime | None = Field(None, description="Date de l'enregistrement")
    quality: str = Field("", description="Jugement : Excellente, Bonne, Courte…")
    frames: int | None = Field(None, description="Nombre de trames MFCC (GMM uniquement)")


class SpeakerStats(BaseModel):
    """Statistiques cumulées d'un locuteur pendant la session."""
    name: str
    n_utterances: int = Field(0, description="Nombre de phrases analysées")
    avg_db: float = Field(0.0, description="Niveau dB moyen")
    info_pct: float = Field(0.0, description="% de phrases classées information")
    noise_pct: float = Field(0.0, description="% de phrases classées bruit (+ cri)")
    total_duration_s: float = Field(0.0, description="Durée totale de parole en secondes")
    info_duration_pct: float = Field(0.0, description="% de la durée en information")
    noise_duration_pct: float = Field(0.0, description="% de la durée en bruit (+ cri)")


class EnrollRequest(BaseModel):
    """Corps optionnel pour personnaliser l'enrôlement (le fichier WAV est en multipart)."""
    # Le nom est dans l'URL ; rien d'autre n'est requis pour l'instant.
    pass


class EnrollResult(BaseModel):
    """Résultat de l'enrôlement vocal."""
    name: str
    db: float
    frames: int | None = None
    quality: str = ""
    engine: str = ""
    warnings: list[str] = Field(default_factory=list)


class QuickTestResult(BaseModel):
    """Résultat du test rapide « Qui parle ? »."""
    who: str = Field(..., description="Nom reconnu ou 'Inconnu'")
    scores: dict[str, float] = Field(default_factory=dict, description="Score par profil")
    noise: bool = Field(False, description="True si l'audio est jugé 'bruit' acoustiquement")
    threshold: float = Field(0.0, description="Seuil de décision utilisé")
    db: float = Field(0.0, description="Niveau dB de l'audio envoyé")


# ---------------------------------------------------------------------------
#  Session — snapshot et historique
# ---------------------------------------------------------------------------

class LiveCaption(BaseModel):
    """Texte provisoire d'une phrase en cours de prononciation."""
    who: str
    text: str


class SessionSnapshot(BaseModel):
    """État complet de la session à un instant t."""
    status: SessionStatus = SessionStatus.idle
    mode: SessionMode | None = None
    speakers: dict[str, SpeakerStats] = Field(default_factory=dict)
    dropped: int = Field(0, description="Segments abandonnés (file pleine)")
    history: list[Utterance] = Field(default_factory=list, description="Dernières phrases (borné)")
    live: LiveCaption | None = Field(None, description="Texte provisoire en cours (sous-titres en direct)")


class LabelCounts(BaseModel):
    """Compteurs globaux par type de phrase."""
    information: int = 0
    bavardage: int = 0
    bruit: int = 0
    cri: int = 0


# ---------------------------------------------------------------------------
#  Configuration
# ---------------------------------------------------------------------------

class AppConfig(BaseModel):
    """Réglages exposés au frontend (lecture / écriture partielle)."""
    app_name: str = "SoundScope"
    silence_db: float = 43.0
    max_db: float = 120.0
    whisper_model: str = "base"
    speaker_backend: str = "resemblyzer"
    languages: list[str] = Field(default_factory=lambda: ["fr", "ar", "en"])
    speakers: list[str] = Field(default_factory=list)
    topic_filter: bool = True
    use_lexicon: bool = True
    calib_offset_db: float = 90.0


class ConfigPatch(BaseModel):
    """Mise à jour partielle de la configuration (seuls les champs envoyés sont modifiés)."""
    topic_text: str | None = None
    anchors: list[str] | None = None
    use_lexicon: bool | None = None
    silence_db: float | None = None


# ---------------------------------------------------------------------------
#  Messages WebSocket — /ws/dashboard (serveur → client)
# ---------------------------------------------------------------------------

class WsMessageType(str, Enum):
    """Types de messages poussés sur /ws/dashboard."""
    utterance = "utterance"     # nouvelle phrase analysée
    snapshot = "snapshot"       # état complet (envoyé à la connexion, puis périodiquement)
    status = "status"           # changement d'état de la session
    error = "error"             # erreur du pipeline


class WsUtteranceMessage(BaseModel):
    """Message WebSocket : nouvelle phrase analysée."""
    type: WsMessageType = WsMessageType.utterance
    data: Utterance


class WsSnapshotMessage(BaseModel):
    """Message WebSocket : snapshot complet de la session."""
    type: WsMessageType = WsMessageType.snapshot
    data: SessionSnapshot


class WsStatusMessage(BaseModel):
    """Message WebSocket : changement d'état."""
    type: WsMessageType = WsMessageType.status
    status: SessionStatus
    message: str = ""


class WsErrorMessage(BaseModel):
    """Message WebSocket : erreur du pipeline."""
    type: WsMessageType = WsMessageType.error
    message: str
    detail: str = ""


# ---------------------------------------------------------------------------
#  Insights & LLM
# ---------------------------------------------------------------------------

class KeywordItem(BaseModel):
    mot: str
    stem: str = ""
    score: float = 0.0


class ContributionItem(BaseModel):
    name: str
    secondes: float = 0.0
    information: int = 0
    bavardage: int = 0
    autres: int = 0
    mots: list[str] = Field(default_factory=list)


class AtmosphereInfo(BaseModel):
    label: str = ""
    info_pct: float = 0.0
    bav_pct: float = 0.0
    cris: int = 0
    pic_db: float = 0.0


class InsightsResult(BaseModel):
    """Analyse automatique hors ligne de la séance."""
    n: int = 0
    topic: str = ""
    keywords: list[KeywordItem] = Field(default_factory=list)
    expressions: list[str] = Field(default_factory=list)
    summary: list[dict[str, str]] = Field(default_factory=list)
    people: dict[str, ContributionItem] = Field(default_factory=dict)
    atmosphere: AtmosphereInfo = Field(default_factory=AtmosphereInfo)


class LlmRequest(BaseModel):
    """Requête pour générer un résumé LLM."""
    provider: str | None = Field(None, description="'groq', 'gemini', 'anthropic' ou auto")


class LlmResponse(BaseModel):
    """Réponse du résumé LLM."""
    text: str
    model: str = ""
    provider: str = ""


# ---------------------------------------------------------------------------
#  Réponses génériques
# ---------------------------------------------------------------------------

class OkResponse(BaseModel):
    ok: bool = True
    message: str = ""


class ErrorResponse(BaseModel):
    ok: bool = False
    error: str
    detail: str = ""

