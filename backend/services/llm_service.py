"""Service LLM — wrappe noise_detect/llm.py."""
from __future__ import annotations

from backend.models.schemas import LlmResponse


def is_available() -> bool:
    """Vérifie si au moins un fournisseur LLM est configuré."""
    from noise_detect import llm
    return llm.available()


def get_provider() -> str | None:
    """Retourne le fournisseur détecté ('groq', 'gemini', 'anthropic') ou None."""
    from noise_detect import llm
    return llm.provider()


def get_provider_label(provider: str | None = None) -> str:
    """Nom lisible du fournisseur."""
    from noise_detect import llm
    return llm.label(provider)


def summarize(history: list[dict], provider: str | None = None) -> LlmResponse:
    """Génère un résumé LLM à partir de l'historique de la séance.

    Lève RuntimeError si pas de clé API ou si le fournisseur échoue.
    """
    from noise_detect import llm, insights

    transcript = insights.format_transcript(history)
    if not transcript.strip():
        raise RuntimeError("Rien à résumer : aucune phrase enregistrée.")

    text = llm.summarize(transcript, provider_name=provider)
    return LlmResponse(
        text=text,
        model=getattr(llm, "last_model", "") or "",
        provider=provider or llm.provider() or "",
    )

