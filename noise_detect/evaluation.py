"""Évaluation complète de l'identification des voix.

Ce module ne dépend ni de Streamlit ni du micro : il ne manipule que des
« essais » (dicts) et calcule les métriques. L'onglet « Évaluation » de
``app.py`` s'en sert, et ``test_identification.py`` réutilise les mêmes
fonctions pour que le test en ligne de commande et l'interface racontent
exactement la même histoire.

Un essai est un dict :

    true        prénom attendu, ou "Inconnu"
    scores      {profil: score} renvoyé par le moteur (plus grand = plus proche)
    forced      "Inconnu" si l'acoustique a classé le son en bruit, sinon None
    condition   code de condition (C1, C2, …)
    duree       durée de l'essai en secondes
    langue      "fr" | "dar" | "ar" | …
    distance    distance approximative au micro, en mètres
    human       pronostic humain optionnel (prénom, "Inconnu" ou "")
    db          niveau sonore mesuré, si disponible
"""
from __future__ import annotations

import csv
import io
import json
import os
import time
from dataclasses import asdict, dataclass

UNKNOWN = "Inconnu"

# Phrases de test : mélange français / darija / arabe, pour ne pas tester
# seulement une prononciation apprise par cœur pendant l'enrôlement.
PHRASES = [
    "Aujourd'hui nous testons notre projet de détection de bruit.",
    "Le professeur nous a demandé de présenter une démonstration.",
    "كيداير؟ لاباس عليك؟ شنو كدير دابا؟",
    "Je parle normalement, à ma distance habituelle du micro.",
    "غادي نكملو هاد المشروع قبل نهار واحد وعشرين",
    "Hier, j'ai travaillé sur le tableau de bord toute la soirée.",
    "On répète encore une fois pour être sûr du résultat.",
    "هذا مشروع جميل ونتمنى أن ينجح في العرض",
    "Le relais coupe le circuit quand la bobine n'est plus alimentée.",
    "On échantillonne le signal avec le convertisseur analogique numérique.",
    "Le transistor fonctionne en commutation dans ce montage.",
    "Attends, tu as vu la nouvelle affiche à l'entrée ?",
]


@dataclass(frozen=True)
class Condition:
    """Une condition d'essai du protocole d'évaluation."""

    code: str
    label: str
    hint: str
    seconds: float = 4.0
    kind: str = "known"          # known | unknown
    langue: str = "fr"
    distance: float = 0.5

    def as_dict(self):
        return asdict(self)


CONDITIONS = (
    Condition("C1", "Référence", "50 cm, voix normale, français", 4.0, "known", "fr", 0.5),
    Condition("C2", "Distance", "1,5 à 2 m du micro, voix normale", 5.0, "known", "fr", 2.0),
    Condition("C3", "Voix basse", "voix basse ou chuchotée", 4.0, "known", "fr", 0.5),
    Condition("C4", "Voix forte", "voix forte, sans crier", 4.0, "known", "fr", 0.5),
    Condition("C5", "Darija / arabe", "une phrase en darija puis en arabe", 5.0, "known", "dar", 0.5),
    Condition("C6", "Phrase courte", "2 secondes seulement", 2.0, "known", "fr", 0.5),
    Condition("C7", "Chevauchement", "deux personnes parlent, la première domine", 6.0, "known", "fr", 0.5),
    Condition("C8", "Inconnu + bruit", "voix étrangère puis bruit de table", 4.0, "unknown", "", 0.5),
    Condition("C9", "Autre jour", "même protocole, mais une autre séance", 5.0, "known", "fr", 0.5),
)
CONDITION_BY_CODE = {c.code: c for c in CONDITIONS}
DEFAULT_CODES = ("C1", "C2", "C5", "C8")


# --------------------------------------------------------------------------- décision
def predict(scores, threshold):
    """Profil le plus proche, ou « Inconnu » sous le seuil."""
    if not scores:
        return UNKNOWN
    best = max(scores, key=scores.get)
    return best if scores[best] >= threshold else UNKNOWN


def decision(trial, threshold):
    """Comme le pipeline : un son jugé « bruit » n'est jamais identifié."""
    return trial.get("forced") or predict(trial.get("scores") or {}, threshold)


# --------------------------------------------------------------------------- métriques de base
def confusion(trials, names, threshold):
    """Matrice de confusion {vrai: {reconnu: nombre}}."""
    labels = list(names) + [UNKNOWN]
    m = {t: {p: 0 for p in labels} for t in labels}
    for tr in trials:
        true = tr.get("true", UNKNOWN)
        if true not in m:                       # prénom retiré de l'équipe depuis l'essai
            m[true] = {p: 0 for p in labels}
            for row in m.values():
                row[true] = 0
        m[true][decision(tr, threshold)] = m[true].get(decision(tr, threshold), 0) + 1
    return m


def accuracy_by_label(trials, threshold):
    out = {}
    for tr in trials:
        true = tr.get("true", UNKNOWN)
        ok, tot = out.get(true, (0, 0))
        out[true] = (ok + (decision(tr, threshold) == true), tot + 1)
    return out


def ranking_accuracy(trials):
    """Le bon profil est-il le plus proche, quel que soit le seuil ?"""
    out = {}
    for t in trials:
        if t.get("true") == UNKNOWN or t.get("forced"):
            continue
        ok, tot = out.get(t["true"], (0, 0))
        scores = t.get("scores") or {}
        vals = list(scores.values())
        if not scores:
            out[t["true"]] = (ok, tot + 1)
            continue
        best = max(scores, key=scores.get)
        hit = best == t["true"] and len(set(vals)) > 1
        out[t["true"]] = (ok + hit, tot + 1)
    return out


def best_threshold(trials):
    """Seuil qui sépare le mieux les vraies voix des imposteurs.

    Retourne ``(seuil, refus_à_tort, accepté_à_tort)`` ou ``None`` si les
    essais ne contiennent pas à la fois une cible et un imposteur.
    """
    trials = [t for t in trials if not t.get("forced")]
    target = [t["scores"][t["true"]] for t in trials
              if t.get("true") in (t.get("scores") or {})]
    impostor = [s for t in trials for n, s in (t.get("scores") or {}).items()
                if n != t.get("true")]
    vals = sorted(set(target + impostor))
    if not target or not impostor:
        return None
    points = [vals[0] - 0.01] + [(a + b) / 2 for a, b in zip(vals, vals[1:])] + [vals[-1] + 0.01]
    good = [sum(x >= p for x in target) + sum(y < p for y in impostor) for p in points]
    top = [p for p, g in zip(points, good) if g == max(good)]
    thr = top[len(top) // 2]                    # milieu du plateau
    frr = sum(x < thr for x in target) / len(target)
    far = sum(y >= thr for y in impostor) / len(impostor)
    return thr, frr, far


def margins(trials, threshold):
    """Écart moyen entre le meilleur score et le deuxième, sur les essais réussis."""
    gaps = []
    for t in trials:
        if t.get("true") != UNKNOWN and decision(t, threshold) == t.get("true"):
            s = sorted((t.get("scores") or {}).values(), reverse=True)
            if len(s) > 1:
                gaps.append(s[0] - s[1])
    return sum(gaps) / len(gaps) if gaps else None


# --------------------------------------------------------------------------- vérification / EER
def _genuine(trials, names):
    return [t for t in trials if t.get("true") in names and not t.get("forced")]


def _unknown(trials):
    return [t for t in trials if t.get("true") == UNKNOWN and not t.get("forced")]


def verification_pairs(trials, names):
    """Scores des vraies voix (cibles) et de tous les autres profils (imposteurs).

    Les essais « Inconnu » n'ont pas de cible : tous leurs scores sont des
    imposteurs. Les essais classés « bruit » sont écartés, comme dans
    ``best_threshold`` : ils n'arrivent jamais à l'identification.
    """
    names = set(names)
    targets, impostors = [], []
    for t in trials:
        if t.get("forced"):
            continue
        scores = t.get("scores") or {}
        true = t.get("true")
        if true in scores:
            targets.append(float(scores[true]))
        for n, s in scores.items():
            if n != true:
                impostors.append(float(s))
    return targets, impostors


def roc_points(targets, impostors, n=80):
    """Courbe FAR/FRR : un point par seuil observé (au plus ``n`` points)."""
    if not targets or not impostors:
        return []
    vals = sorted(set(targets) | set(impostors))
    if len(vals) > n:
        idx = sorted({round(i * (len(vals) - 1) / (n - 1)) for i in range(n)})
        vals = [vals[i] for i in idx]
    points = []
    for thr in vals:
        frr = sum(x < thr for x in targets) / len(targets)
        far = sum(y >= thr for y in impostors) / len(impostors)
        points.append({"seuil": float(thr), "FRR": frr, "FAR": far})
    return points


def eer(targets, impostors):
    """Equal Error Rate et seuil associé (None si données insuffisantes)."""
    points = roc_points(targets, impostors, n=400)
    if not points:
        return None, None
    best = min(points, key=lambda p: abs(p["FRR"] - p["FAR"]))
    return (best["FRR"] + best["FAR"]) / 2, best["seuil"]


def open_set_rates(trials, names, threshold):
    """Taux en identification ouverte (4 personnes connues + inconnus)."""
    genuine = _genuine(trials, names)
    unknown = _unknown(trials)
    noise = [t for t in trials if t.get("forced")]
    errors = sum(decision(t, threshold) != t.get("true") for t in genuine)
    rejected = sum(decision(t, threshold) == UNKNOWN for t in genuine)
    accepted = sum(decision(t, threshold) != UNKNOWN for t in unknown)
    noise_accepted = sum(decision(t, threshold) != UNKNOWN for t in noise)
    return {
        "n_genuine": len(genuine),
        "n_unknown": len(unknown),
        "n_noise": len(noise),
        "error_rate": errors / len(genuine) if genuine else None,
        "frr": rejected / len(genuine) if genuine else None,
        "far": accepted / len(unknown) if unknown else None,
        "noise_accept": noise_accepted / len(noise) if noise else None,
    }


def summary(trials, names, threshold):
    """Toutes les métriques d'un lot d'essais, prêtes pour l'affichage."""
    names = list(names)
    acc = accuracy_by_label(trials, threshold)
    rank = ranking_accuracy(trials)
    m = confusion(trials, names, threshold)
    rates = open_set_rates(trials, names, threshold)
    targets, impostors = verification_pairs(trials, names)
    eer_value, eer_thr = eer(targets, impostors)
    total = len(trials)
    correct = sum(ok for ok, _ in acc.values())

    per_speaker = {}
    for n in names:
        ok, tot = acc.get(n, (0, 0))
        wrong = {k: v for k, v in m.get(n, {}).items() if k not in (n, UNKNOWN) and v}
        per_speaker[n] = {
            "ok": ok, "n": tot,
            "accuracy": ok / tot if tot else None,
            "confused_with": wrong,
            "rank_ok": rank.get(n, (0, 0))[0],
            "rank_n": rank.get(n, (0, 0))[1],
        }
    unknown_trials = _unknown(trials)
    unk_ok = sum(decision(t, threshold) == UNKNOWN for t in unknown_trials)
    unknown = {
        "ok": unk_ok, "n": len(unknown_trials),
        "accuracy": unk_ok / len(unknown_trials) if unknown_trials else None,
        "confused_with": {k: v for k, v in m.get(UNKNOWN, {}).items() if k != UNKNOWN and v},
    }
    return {
        "n": total,
        "correct": correct,
        "accuracy": correct / total if total else None,
        "error_rate": rates["error_rate"],
        "frr": rates["frr"],
        "far": rates["far"],
        "noise_accept": rates["noise_accept"],
        "n_genuine": rates["n_genuine"],
        "n_unknown": rates["n_unknown"],
        "n_noise": rates["n_noise"],
        "eer": eer_value,
        "eer_threshold": eer_thr,
        "margin": margins(trials, threshold),
        "threshold": threshold,
        "per_speaker": per_speaker,
        "unknown": unknown,
        "confusion": m,
        "ranking": {n: {"ok": rank.get(n, (0, 0))[0], "n": rank.get(n, (0, 0))[1]}
                    for n in names},
    }


def by_condition(trials, names, threshold):
    """Un résumé par condition, dans l'ordre d'apparition des essais."""
    codes = []
    for t in trials:
        code = t.get("condition") or "?"
        if code not in codes:
            codes.append(code)
    return {code: summary([t for t in trials if (t.get("condition") or "?") == code],
                          names, threshold)
            for code in codes}


# --------------------------------------------------------------------------- pronostic humain
def human_summary(trials, threshold=0.0):
    """Compare les pronostics humains à la vérité, si l'option a été utilisée."""
    rows = [t for t in trials if t.get("human")]
    if not rows:
        return None
    ok = sum(t["human"] == t.get("true") for t in rows)
    return {
        "ok": ok, "n": len(rows),
        "accuracy": ok / len(rows),
        "rows": [{"vrai": t.get("true"), "humain": t.get("human"),
                  "reconnu": decision(t, threshold),
                  "ok_humain": t["human"] == t.get("true")} for t in rows],
    }


# --------------------------------------------------------------------------- plan d'essais
def _step(true, cond, txt, noise=False, extra=None):
    step = {
        "true": true, "condition": cond.code, "duree": cond.seconds,
        "langue": cond.langue, "distance": cond.distance,
        "txt": txt, "noise": noise, "human": "",
    }
    if extra:
        step.update(extra)
    return step


def plan_steps(present, per_person=2, codes=DEFAULT_CODES, extras=True):
    """Construit la liste d'essais à faire passer.

    Les personnes tournent à chaque tour (round-robin) pour éviter qu'une
    personne parle toujours en premier. La condition C8 ajoute deux voix
    inconnues et un bruit ; C7 fait parler deux personnes ensemble.
    """
    present = [p for p in present if p]
    steps = []
    for code in codes:
        cond = CONDITION_BY_CODE.get(code)
        if cond is None:
            continue
        if cond.kind == "unknown":
            if not extras:
                continue
            steps.append(_step(UNKNOWN, cond,
                               "Une voix NON enregistrée parle (vidéo, podcast, personne extérieure)"))
            steps.append(_step(UNKNOWN, cond,
                               "Une autre voix NON enregistrée (ou la même personne qui change de ton)"))
            steps.append(_step(UNKNOWN, cond,
                               "BRUIT : claquez des mains ou tapez sur la table (personne ne parle)",
                               noise=True))
            continue
        if code == "C7" and len(present) >= 2:
            for _ in range(int(per_person)):
                for j, p in enumerate(present):
                    other = present[(j + 1) % len(present)]
                    steps.append(_step(p, cond,
                                       f"{p} parle en même temps que {other} : {p} domine",
                                       extra={"other": other}))
            continue
        for _ in range(int(per_person)):
            for p in present:
                steps.append(_step(p, cond, f"{p} parle"))
    return steps


def estimate_seconds(steps):
    return sum(float(s.get("duree", 0)) for s in steps)


# --------------------------------------------------------------------------- export / sauvegarde
def to_csv(trials, names, threshold):
    """CSV lisible dans Excel (séparateur « ; », BOM ajouté à l'encodage)."""
    names = list(names)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["condition", "vrai", "reconnu", "ok", "humain", "ok_humain", "marge",
                "duree_s", "langue", "distance_m", "force", "dB"] + names)
    for t in trials:
        scores = t.get("scores") or {}
        vals = sorted(scores.values(), reverse=True)
        gap = (vals[0] - vals[1]) if len(vals) > 1 else ""
        pred = decision(t, threshold)
        human = t.get("human") or ""
        w.writerow([
            t.get("condition", ""), t.get("true", ""), pred, int(pred == t.get("true")),
            human, (int(human == t.get("true")) if human else ""),
            (f"{gap:.3f}" if gap != "" else ""),
            t.get("duree", ""), t.get("langue", ""), t.get("distance", ""),
            t.get("forced") or "",
            (f"{t['db']:.1f}" if t.get("db") is not None else ""),
        ] + [f"{scores.get(n, 0):.3f}" for n in names])
    return buf.getvalue()


def save_evaluation(trials, meta, directory):
    """Écrit l'évaluation complète en JSON et retourne le chemin du fichier."""
    os.makedirs(directory, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = os.path.join(directory, f"evaluation_{stamp}.json")
    suffix = 1
    while os.path.exists(path):                 # deux évaluations dans la même seconde
        path = os.path.join(directory, f"evaluation_{stamp}_{suffix}.json")
        suffix += 1
    payload = {
        "created": time.time(),
        "created_str": time.strftime("%Y-%m-%d %H:%M:%S"),
        "meta": dict(meta or {}),
        "trials": trials,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    return path


def load_evaluations(directory):
    """Toutes les évaluations enregistrées, de la plus récente à la plus ancienne."""
    out = []
    if not os.path.isdir(directory):
        return out
    for fn in sorted(os.listdir(directory), reverse=True):
        if not (fn.startswith("evaluation_") and fn.endswith(".json")):
            continue
        try:
            with open(os.path.join(directory, fn), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        data["file"] = fn
        out.append(data)
    return out


def active_engine(config_backend=None):
    """Moteur probablement utilisé, sans charger torch ni les profils.

    Reproduit la logique de ``speakers.make_speaker_id`` : GMM si demandé, si
    seuls des profils GMM existent, ou si torch/resemblyzer ne sont pas
    installés. Le moteur réellement utilisé reste affiché après le premier essai.
    """
    import importlib.util

    from . import config as C
    from .speakers import _only_gmm_profiles

    backend = (config_backend or C.SPEAKER_BACKEND).lower()
    if backend == "gmm" or _only_gmm_profiles():
        return "gmm"
    if importlib.util.find_spec("torch") is None or importlib.util.find_spec("resemblyzer") is None:
        return "gmm"
    return "resemblyzer"
