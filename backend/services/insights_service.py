"""Service insights — wrappe noise_detect/insights.py."""
from __future__ import annotations

from backend.models.schemas import (
    InsightsResult,
    KeywordItem,
    ContributionItem,
    AtmosphereInfo,
)


def analyze_session(history: list[dict]) -> InsightsResult:
    """Analyse hors ligne de la séance à partir de l'historique du Tracker."""
    from noise_detect import insights

    data = insights.analyze(history)

    keywords = [
        KeywordItem(mot=w["mot"], stem=w.get("stem", ""), score=w.get("score", 0.0))
        for w in data.get("keywords", [])
    ]

    people = {}
    for name, p in data.get("people", {}).items():
        people[name] = ContributionItem(
            name=name,
            secondes=p.get("secondes", 0.0),
            information=p.get("information", 0),
            bavardage=p.get("bavardage", 0),
            autres=p.get("autres", 0),
            mots=p.get("mots", []),
        )

    atmo = data.get("atmosphere", {})
    atmosphere = AtmosphereInfo(
        label=atmo.get("label", ""),
        info_pct=atmo.get("info_pct", 0.0),
        bav_pct=atmo.get("bav_pct", 0.0),
        cris=atmo.get("cris", 0),
        pic_db=atmo.get("pic_db", 0.0),
    )

    return InsightsResult(
        n=data.get("n", 0),
        topic=data.get("topic", ""),
        keywords=keywords,
        expressions=data.get("expressions", []),
        summary=data.get("summary", []),
        people=people,
        atmosphere=atmosphere,
    )


def generate_markdown(history: list[dict], app_name: str = "SoundScope") -> str:
    """Génère le résumé Markdown de la séance."""
    from noise_detect import insights

    data = insights.analyze(history)
    return insights.to_markdown(data, app_name)

