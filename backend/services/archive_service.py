"""Archives des séances — lecture, normalisation et comparaison.

Les séances sont enregistrées par ``SessionManager._save_session`` sous la forme
brute du ``Tracker`` (clés ``personne``, ``dB``, ``type``, ``t``...). Ce module
convertit ces fichiers en structures stables pour l'interface :

- ``list_sessions``     : résumés triés du plus récent au plus ancien ;
- ``load_session``      : séance normalisée + recommandations pédagogiques ;
- ``compare_sessions``  : comparaison de deux séances, locuteur par locuteur ;
- ``session_trends``    : évolution des indicateurs au fil des séances.

Tout est en lecture seule : aucun fichier n'est modifié.
"""
from __future__ import annotations

import json
import math
import os
import re
import time
from collections import Counter
from typing import Any, Iterable

from backend.core import settings

# Même convention que backend/routers/session.py : pas de chemin arbitraire.
SAVED_NAME = re.compile(r"^seance_\d{8}_\d{6}\.json$")

LABELS = ("information", "bavardage", "bruit", "cri")
NOISE_LABELS = ("bruit", "cri")

# Seuils utilisés par les recommandations (valeurs alignées sur le tableau de bord).
NOISE_ALERT_PCT = 15.0
INFO_LOW_PCT = 50.0
MONOPOLY_ALERT_PCT = 55.0
LOUD_AVG_DB = 75.0
BALANCE_LOW = 0.45


# ---------------------------------------------------------------------------
#  Utilitaires
# ---------------------------------------------------------------------------

def _folder() -> str:
    return settings.SESSIONS_DIR


def _safe_name(name: str) -> str:
    """Lève ``ValueError`` si le nom ne correspond pas à une séance enregistrée."""
    if not SAVED_NAME.match(name or ""):
        raise ValueError("Nom de séance invalide")
    return name


def _path(name: str) -> str:
    return os.path.join(_folder(), _safe_name(name))


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _pct(part: float, total: float) -> float:
    return round(100.0 * part / total, 1) if total else 0.0


def _balance(shares: Iterable[float]) -> float:
    """Entropie normalisée des temps de parole : 0 = un seul parle, 1 = équilibre parfait."""
    values = [max(0.0, float(v)) for v in shares]
    total = sum(values)
    if total <= 0 or len(values) < 2:
        return 0.0
    entropy = -sum((v / total) * math.log(v / total) for v in values if v > 0)
    return round(entropy / math.log(len(values)), 3)


# ---------------------------------------------------------------------------
#  Normalisation
# ---------------------------------------------------------------------------

def _normalize_utterance(row: dict, index: int) -> dict:
    """Une entrée d'historique brute -> ``Utterance`` du contrat API."""
    label = str(row.get("type") or row.get("label") or "bavardage").lower()
    if label not in LABELS:
        label = "bavardage"
    return {
        "id": str(row.get("id") or f"u{index}"),
        "timestamp": _num(row.get("t", row.get("timestamp"))),
        "speaker": str(row.get("personne") or row.get("speaker") or "Inconnu"),
        "db_level": round(_num(row.get("dB", row.get("db_level"))), 1),
        "duration_s": round(_num(row.get("dur", row.get("duration_s"))), 2),
        "transcript": str(row.get("texte") or row.get("transcript") or ""),
        "label": label,
        "language": str(row.get("langue") or row.get("language") or ""),
        "note": str(row.get("note") or ""),
    }


def _normalize_stats(name: str, raw: dict | None) -> dict:
    """Stats brutes du Tracker (ou déjà au format API) -> ``SpeakerStats``."""
    raw = raw or {}
    n = int(_num(raw.get("n", raw.get("n_utterances"))))
    total_duration = _num(raw.get("duree_s", raw.get("total_duration_s")))
    info_duration = _num(raw.get("info_dur_pct", raw.get("info_duration_pct")))
    noise_duration = _num(raw.get("bruit_dur_pct", raw.get("noise_duration_pct")))
    return {
        "name": name,
        "n_utterances": n,
        "avg_db": round(_num(raw.get("db", raw.get("avg_db"))), 1),
        "info_pct": round(_num(raw.get("info_pct")), 1),
        "noise_pct": round(_num(raw.get("noise_pct")), 1),
        "total_duration_s": round(total_duration, 1),
        "info_duration_pct": round(info_duration, 1),
        "noise_duration_pct": round(noise_duration, 1),
    }


def _compute_speakers_history(history: list[dict]) -> dict[str, dict]:
    """Reconstruit les stats par locuteur à partir de l'historique.

    Utilisé en secours si le fichier ne contient pas de bloc ``speakers`` (anciennes
    séances) et pour garantir la cohérence avec les phrases réellement enregistrées.
    """
    names: list[str] = []
    per: dict[str, dict] = {}

    def bucket(name: str) -> dict:
        if name not in per:
            per[name] = {"n": 0, "db": [], "info": 0, "noise": 0,
                         "duration": 0.0, "info_duration": 0.0, "noise_duration": 0.0}
            names.append(name)
        return per[name]

    for row in history:
        b = bucket(row["speaker"])
        b["n"] += 1
        b["db"].append(row["db_level"])
        b["duration"] += row["duration_s"]
        if row["label"] == "information":
            b["info"] += 1
            b["info_duration"] += row["duration_s"]
        elif row["label"] in NOISE_LABELS:
            b["noise"] += 1
            b["noise_duration"] += row["duration_s"]

    out: dict[str, dict] = {}
    for name in names:
        b = per[name]
        n = b["n"]
        duration = b["duration"]
        out[name] = {
            "name": name,
            "n_utterances": n,
            "avg_db": round(sum(b["db"]) / n, 1) if n else 0.0,
            "info_pct": _pct(b["info"], n),
            "noise_pct": _pct(b["noise"], n),
            "total_duration_s": round(duration, 1),
            "info_duration_pct": _pct(b["info_duration"], duration),
            "noise_duration_pct": _pct(b["noise_duration"], duration),
        }
    return out


# ---------------------------------------------------------------------------
#  Recommandations
# ---------------------------------------------------------------------------

def build_recommendations(summary: dict, speakers: dict[str, dict]) -> list[dict]:
    """Conseils de fin de séance, du plus prioritaire au plus anecdotique."""
    tips: list[dict] = []

    noise_pct = summary["noise_pct"]
    if noise_pct >= NOISE_ALERT_PCT:
        tips.append({
            "severity": "high" if noise_pct >= 25 else "medium",
            "title": "Trop de bruit et de cris",
            "detail": (f"{noise_pct:.0f} % des phrases sont du bruit ou des cris. "
                       "Prévoyez une pause ou rappelez la consigne d'écoute."),
        })

    top = summary.get("top_speaker")
    if top and summary["max_share_pct"] >= MONOPOLY_ALERT_PCT:
        tips.append({
            "severity": "high" if summary["max_share_pct"] >= 70 else "medium",
            "title": f"Monopole de parole : {top}",
            "detail": (f"{top} concentre {summary['max_share_pct']:.0f} % du temps de parole. "
                       "Distribuez la parole avec un tour de table."),
        })

    if summary["n_utterances"] >= 5 and summary["info_pct"] < INFO_LOW_PCT:
        tips.append({
            "severity": "medium",
            "title": "Part d'information faible",
            "detail": (f"Seulement {summary['info_pct']:.0f} % des phrases portent une information. "
                       "Recentrez les échanges sur le sujet du moment."),
        })

    if summary["balance"] < BALANCE_LOW and summary["n_speakers"] >= 2:
        tips.append({
            "severity": "medium",
            "title": "Participation déséquilibrée",
            "detail": ("Les temps de parole sont très inégaux entre les participants. "
                       "Un animateur peut inviter les personnes silencieuses à intervenir."),
        })

    if summary["avg_db"] >= LOUD_AVG_DB:
        tips.append({
            "severity": "medium",
            "title": "Salle bruyante",
            "detail": (f"Niveau moyen de {summary['avg_db']:.0f} dB : au-dessus du confort d'écoute. "
                       "Réduisez les sources de bruit ou rapprochez-vous du micro."),
        })

    if not tips:
        tips.append({
            "severity": "low",
            "title": "Séance équilibrée",
            "detail": "Bonne répartition de la parole et part d'information satisfaisante. Continuez ainsi !",
        })
    return tips


def _summary(history: list[dict], speakers: dict[str, dict], duration_s: float,
             dropped: int = 0) -> dict:
    n = len(history)
    counts = Counter(u["label"] for u in history)
    total_db = sum(u["db_level"] for u in history)
    talk_time = sum(u["duration_s"] for u in history)
    durations = {name: stats["total_duration_s"] for name, stats in speakers.items()}
    total_duration = sum(durations.values())
    shares = [d / total_duration for d in durations.values()] if total_duration else []
    top = max(durations, key=durations.get) if durations and max(durations.values()) > 0 else None
    return {
        "n_utterances": n,
        "n_speakers": len([s for s in speakers.values() if s["n_utterances"] > 0]),
        "avg_db": round(total_db / n, 1) if n else 0.0,
        "info_pct": _pct(counts.get("information", 0), n),
        "chatter_pct": _pct(counts.get("bavardage", 0), n),
        "noise_pct": _pct(counts.get("bruit", 0) + counts.get("cri", 0), n),
        "labels": {label: counts.get(label, 0) for label in LABELS},
        "talk_time_s": round(talk_time, 1),
        "duration_s": round(duration_s, 1),
        "max_share_pct": _pct(max(durations.values(), default=0.0), total_duration),
        "top_speaker": top,
        "balance": _balance(shares),
        "dropped": int(dropped),
    }


# ---------------------------------------------------------------------------
#  Lecture des séances
# ---------------------------------------------------------------------------

def _read(name: str) -> dict:
    with open(_path(name), encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Séance illisible")
    return data


def _session_date(name: str, data: dict) -> float:
    started = _num(data.get("started_at"))
    if started:
        return started
    # Repli : le nom contient AAAAmmjj_HHMMSS.
    m = re.search(r"seance_(\d{8})_(\d{6})", name)
    if m:
        try:
            return time.mktime(time.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S"))
        except ValueError:
            pass
    return 0.0


def normalize_session(name: str, data: dict) -> dict:
    """Fichier brut -> séance normalisée prête pour l'interface."""
    raw_history = data.get("history") or []
    history = [_normalize_utterance(row, i) for i, row in enumerate(raw_history)
               if isinstance(row, dict)]

    raw_speakers = data.get("speakers") or {}
    speakers = {}
    if isinstance(raw_speakers, dict):
        speakers = {str(n): _normalize_stats(str(n), s if isinstance(s, dict) else {})
                    for n, s in raw_speakers.items()}
    # Les phrases sont la source de vérité : on fusionne avec les stats reconstruites.
    rebuilt = _compute_speakers_history(history)
    for speaker, stats in rebuilt.items():
        speakers.setdefault(speaker, stats)
    speakers = {n: s for n, s in speakers.items() if s["n_utterances"] > 0 or n in raw_speakers}

    started = _session_date(name, data)
    ended = _num(data.get("ended_at"))
    if ended <= started:
        ended = max((u["timestamp"] for u in history), default=started)
    duration_s = max(0.0, ended - started)

    summary = _summary(history, speakers, duration_s, int(_num(data.get("dropped"))))
    summary["mode"] = data.get("mode") or "mic"
    summary["started_at"] = started
    summary["ended_at"] = ended

    timeline = []
    for u in history:
        start = max(0.0, u["timestamp"] - started)
        timeline.append({
            "speaker": u["speaker"],
            "start_s": round(start, 2),
            "end_s": round(start + u["duration_s"], 2),
            "label": u["label"],
            "db": u["db_level"],
        })

    return {
        "name": name,
        "mode": summary["mode"],
        "started_at": started,
        "ended_at": ended,
        "duration_s": summary["duration_s"],
        "dropped": summary["dropped"],
        "speakers": speakers,
        "history": history,
        "timeline": timeline,
        "totals": summary,
        "recommendations": build_recommendations(summary, speakers),
    }


def list_sessions() -> list[dict]:
    """Résumés des séances enregistrées, les plus récentes d'abord."""
    folder = _folder()
    if not os.path.isdir(folder):
        return []
    out = []
    for name in os.listdir(folder):
        if not SAVED_NAME.match(name):
            continue
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        try:
            data = _read(name)
        except (OSError, ValueError, json.JSONDecodeError):
            continue
        normalized = normalize_session(name, data)
        totals = normalized["totals"]
        out.append({
            "name": name,
            "mode": normalized["mode"],
            "started_at": normalized["started_at"],
            "ended_at": normalized["ended_at"],
            "duration_s": normalized["duration_s"],
            "size": os.path.getsize(path),
            "n_utterances": totals["n_utterances"],
            "n_speakers": totals["n_speakers"],
            "avg_db": totals["avg_db"],
            "info_pct": totals["info_pct"],
            "chatter_pct": totals["chatter_pct"],
            "noise_pct": totals["noise_pct"],
            "balance": totals["balance"],
            "top_speaker": totals["top_speaker"],
            "max_share_pct": totals["max_share_pct"],
        })
    out.sort(key=lambda s: s["started_at"], reverse=True)
    return out


def load_session(name: str) -> dict:
    return normalize_session(name, _read(name))


def delete_session(name: str) -> bool:
    path = _path(name)
    if not os.path.isfile(path):
        return False
    os.remove(path)
    return True


# ---------------------------------------------------------------------------
#  Comparaison & tendances
# ---------------------------------------------------------------------------

_COMPARE_METRICS = ("info_pct", "chatter_pct", "noise_pct", "avg_db", "n_utterances",
                    "talk_time_s", "duration_s", "balance", "max_share_pct")


def compare_sessions(first: str, second: str) -> dict:
    """Compare deux séances et produit les écarts par locuteur et par indicateur."""
    a = load_session(first)
    b = load_session(second)

    names = sorted(set(a["speakers"]) | set(b["speakers"]))
    duration_a = sum(s["total_duration_s"] for s in a["speakers"].values())
    duration_b = sum(s["total_duration_s"] for s in b["speakers"].values())

    speakers = {}
    for name in names:
        sa = a["speakers"].get(name, {})
        sb = b["speakers"].get(name, {})
        da = _num(sa.get("total_duration_s"))
        db_ = _num(sb.get("total_duration_s"))
        speakers[name] = {
            "name": name,
            "first_duration_s": round(da, 1),
            "second_duration_s": round(db_, 1),
            "first_share_pct": _pct(da, duration_a),
            "second_share_pct": _pct(db_, duration_b),
            "delta_share_pct": round(_pct(db_, duration_b) - _pct(da, duration_a), 1),
            "first_info_pct": _num(sa.get("info_pct")),
            "second_info_pct": _num(sb.get("info_pct")),
            "delta_info_pct": round(_num(sb.get("info_pct")) - _num(sa.get("info_pct")), 1),
        }

    metrics = {}
    for key in _COMPARE_METRICS:
        va = _num(a["totals"].get(key))
        vb = _num(b["totals"].get(key))
        metrics[key] = {
            "first": round(va, 1),
            "second": round(vb, 1),
            "delta": round(vb - va, 1),
        }

    verdict = []
    info = metrics["info_pct"]["delta"]
    noise = metrics["noise_pct"]["delta"]
    balance = metrics["balance"]["delta"]
    if info > 2:
        verdict.append(f"La part d'information progresse de {info:+.0f} points.")
    elif info < -2:
        verdict.append(f"La part d'information recule de {info:+.0f} points.")
    else:
        verdict.append("La part d'information reste stable.")
    if noise < -2:
        verdict.append(f"Le bruit diminue de {abs(noise):.0f} points : bonne amélioration.")
    elif noise > 2:
        verdict.append(f"Le bruit augmente de {noise:.0f} points : à surveiller.")
    if balance > 0.03:
        verdict.append("La parole est mieux répartie entre les participants.")
    elif balance < -0.03:
        verdict.append("La parole est moins bien répartie qu'avant.")

    return {
        "first": {"name": first, "totals": a["totals"], "recommendations": a["recommendations"]},
        "second": {"name": second, "totals": b["totals"], "recommendations": b["recommendations"]},
        "speakers": speakers,
        "metrics": metrics,
        "verdict": verdict,
    }


def session_trends(limit: int = 30) -> list[dict]:
    """Évolution des indicateurs, de la plus ancienne à la plus récente."""
    sessions = list_sessions()[: max(1, limit)]
    sessions.reverse()
    return [
        {
            "name": s["name"],
            "started_at": s["started_at"],
            "date": time.strftime("%d/%m %H:%M", time.localtime(s["started_at"]))
            if s["started_at"] else "—",
            "info_pct": s["info_pct"],
            "chatter_pct": s["chatter_pct"],
            "noise_pct": s["noise_pct"],
            "avg_db": s["avg_db"],
            "balance": round(s["balance"] * 100, 1),
            "n_utterances": s["n_utterances"],
            "n_speakers": s["n_speakers"],
        }
        for s in sessions
    ]
