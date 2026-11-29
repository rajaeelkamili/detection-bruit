"""Analyse automatique de la séance (traitement du langage léger, hors ligne).

À partir de tout ce qui a été dit (tracker.history), on calcule : le sujet détecté, les mots et
expressions qui reviennent, un résumé par phrases-clés (méthode extractive), le temps de parole et
les mots-clés de chacun, et l'ambiance générale. Aucun modèle à télécharger : tout est calculé ici."""
import math
import re
from collections import Counter, defaultdict

from . import relevance as R

_WORD = re.compile(r"\w+", re.UNICODE)


def _stems_with_forms(text):
    """[(mot tel que dit, racine)] pour les mots porteurs de contenu."""
    out = []
    for raw in _WORD.findall(str(text).lower()):
        st = R.stem(R.normalize(raw).strip())
        if len(st) >= 3 and st not in R.STOPWORDS and st not in R.CHATTER_MARKERS and not st.isdigit():
            out.append((raw, st))
    return out


def keywords(history, k=10, kinds=("information",)):
    """Mots qui reviennent dans plusieurs phrases. Retourne [{'mot', 'score'}] du plus important au moins."""
    docs = [h for h in history if h["type"] in kinds and h["texte"].strip()]
    df, tf, forms = Counter(), Counter(), defaultdict(Counter)
    for h in docs:
        pairs = _stems_with_forms(h["texte"])
        for raw, st in pairs:
            tf[st] += 1
            forms[st][raw] += 1
        for st in {st for _, st in pairs}:
            df[st] += 1
    min_df = 2 if len(docs) >= 6 else 1                  # avec beaucoup de phrases, un mot isolé n'est pas un sujet
    ranked = [(df[s] + 0.5 * (tf[s] - df[s]), len(s), s) for s in df if df[s] >= min_df]
    ranked.sort(reverse=True)
    return [{"mot": forms[s].most_common(1)[0][0], "stem": s, "score": sc} for sc, _, s in ranked[:k]]


def expressions(history, k=5, kinds=("information",)):
    """Paires de mots consécutifs qui reviennent au moins deux fois."""
    c, forms = Counter(), {}
    for h in history:
        if h["type"] not in kinds:
            continue
        pairs = _stems_with_forms(h["texte"])
        for (r1, s1), (r2, s2) in zip(pairs, pairs[1:]):
            c[(s1, s2)] += 1
            forms.setdefault((s1, s2), f"{r1} {r2}")
    return [forms[p] for p, n in c.most_common(k) if n >= 2]


def topic_label(kws, n=3):
    return ", ".join(w["mot"] for w in kws[:n])


def summary(history, n=4, kinds=("information",)):
    """Résumé extractif : les phrases qui contiennent le plus de mots importants, sans doublons."""
    docs = [h for h in history if h["type"] in kinds and len(h["texte"].split()) >= 4]
    weight = {w["stem"]: w["score"] for w in keywords(history, k=30, kinds=kinds)}
    scored = []
    for i, h in enumerate(docs):
        stems = {st for _, st in _stems_with_forms(h["texte"])}
        if not stems:
            continue
        scored.append((sum(weight.get(s, 0) for s in stems) / math.sqrt(len(stems)), i, stems, h))
    scored.sort(key=lambda x: x[0], reverse=True)
    chosen = []
    for sc, i, stems, h in scored:
        if sc <= 0:
            break
        if all(len(stems & c[2]) / len(stems | c[2]) < 0.6 for c in chosen):      # pas deux fois la même idée
            chosen.append((sc, i, stems, h))
        if len(chosen) == n:
            break
    return [{"personne": h["personne"], "texte": h["texte"].strip()} for _, i, _, h in sorted(chosen, key=lambda x: x[1])]


def contributions(history):
    """Par personne : temps de parole, phrases d'information / de bavardage, mots-clés."""
    out = {}
    for h in history:
        d = out.setdefault(h["personne"], {"secondes": 0.0, "information": 0, "bavardage": 0, "autres": 0})
        d["secondes"] += h.get("dur", 0.0)
        if h["type"] == "information":
            d["information"] += 1
        elif h["type"] == "bavardage":
            d["bavardage"] += 1
        else:
            d["autres"] += 1
    for name, d in out.items():
        mine = [h for h in history if h["personne"] == name]
        d["mots"] = [w["mot"] for w in keywords(mine, k=3)]
    return out


def atmosphere(history):
    n = len(history)
    if n < 5:
        return {"label": "Pas encore assez de données", "info_pct": 0, "bav_pct": 0, "cris": 0, "pic_db": 0,
                "engagement": 0}
    info = sum(h["type"] == "information" for h in history)
    bav = sum(h["type"] == "bavardage" for h in history)
    pct = 100 * info / n
    label = ("📘 Séance studieuse" if pct >= 70 else "⚖️ Séance mixte" if pct >= 40 else "💬 Séance très bavarde")
    # engagement : info * équilibre de parole (1 - gini des secondes par personne)
    secs = defaultdict(float)
    for h in history:
        secs[h["personne"]] += h.get("dur", 0.0)
    vals = [v for v in secs.values() if v > 0]
    if vals:
        vals_sorted = sorted(vals)
        n_p = len(vals_sorted)
        cum = sum((i + 1) * v for i, v in enumerate(vals_sorted))
        gini = (2 * cum) / (n_p * sum(vals_sorted)) - (n_p + 1) / n_p
        balance = max(0.0, 1.0 - gini)
    else:
        balance = 0.0
    engagement = round(pct * balance, 1)
    # interruptions approximatives : phrases dont le début est à moins de 1 s de la fin de la précédente
    iv = 0
    prev_t = None
    for h in history:
        if prev_t is not None and (h["t"] - prev_t) < 1.0:
            iv += 1
        prev_t = h["t"] + h.get("dur", 0.0)
    return {"label": label, "info_pct": pct, "bav_pct": 100 * bav / n,
            "cris": sum(h["type"] == "cri" for h in history), "pic_db": max(h["dB"] for h in history),
            "engagement": engagement, "interruptions": iv}


def analyze(history):
    kws = keywords(history)
    return {"n": len(history), "topic": topic_label(kws), "keywords": kws, "expressions": expressions(history),
            "summary": summary(history), "people": contributions(history), "atmosphere": atmosphere(history)}


def format_transcript(history, limit_chars=6000):
    """Texte de la séance, du début à la fin, pour un résumé par un modèle de langage."""
    lines = [f'[{h["personne"]} · {h["type"]}] {h["texte"].strip()}' for h in history if h["texte"].strip()]
    text = "\n".join(lines)
    return text[-limit_chars:] if len(text) > limit_chars else text


def to_pdf(text, title="SoundScope"):
    """Génère un PDF minimal (texte brut) à partir d'un texte, sans dépendance externe."""
    # Encodage WinAnsi (latin-1) pour les polices standard PDF
    safe_lines = []
    for line in str(text).splitlines():
        try:
            safe_lines.append(line.encode("latin-1", "replace").decode("latin-1"))
        except Exception:
            safe_lines.append(line.encode("ascii", "replace").decode("ascii"))
    content = "BT\n/F1 10 Tf\n50 780 Td\n14 TL\n"
    for line in safe_lines:
        esc = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content += f"({esc}) Tj T*\n"
    content += "ET\n"
    content_bytes = content.encode("latin-1")
    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Length %d >>\nstream\n" % len(content_bytes) + content_bytes + b"\nendstream")
    # assemble
    out = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode("ascii") + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode("ascii")
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n").encode("ascii")
    return out


def to_markdown(data, app_name="SoundScope"):
    a = data["atmosphere"]
    out = [f"# Résumé de la séance – {app_name}", "",
           f"**Sujet détecté :** {data['topic'] or '—'}", f"**Ambiance :** {a['label']}", ""]
    if data["keywords"]:
        out += ["## Mots qui reviennent", ", ".join(w["mot"] for w in data["keywords"]), ""]
    if data["expressions"]:
        out += ["## Expressions", ", ".join(data["expressions"]), ""]
    if data["summary"]:
        out += ["## Phrases clés"] + [f"- **{s['personne']}** : {s['texte']}" for s in data["summary"]] + [""]
    if data["people"]:
        out += ["## Contributions"]
        for n, d in data["people"].items():
            out.append(f"- **{n}** : {d['secondes']:.0f} s de parole, {d['information']} information(s), "
                       f"{d['bavardage']} bavardage(s). Mots : {', '.join(d['mots']) or '—'}")
    return "\n".join(out)