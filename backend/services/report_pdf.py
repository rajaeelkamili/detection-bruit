"""Rapport PDF de fin de séance : statistiques par personne, graphiques, résumé IA, transcription.

Construit avec reportlab (graphiques compris, sans matplotlib). Les données viennent de
l'historique du Tracker (séance en cours) ou d'une séance enregistrée dans sessions/.
"""
from __future__ import annotations

import io
import os
import re
import time
from collections import defaultdict

from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.fonts import addMapping
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

# Couleurs des catégories (mêmes repères que le tableau de bord)
C_INFO = colors.HexColor("#2E7D5B")
C_BAV = colors.HexColor("#E0A030")
C_BRUIT = colors.HexColor("#9AA3AD")
C_CRI = colors.HexColor("#C0392B")
C_ACCENT = colors.HexColor("#3B5BDB")
C_GRID = colors.HexColor("#E3E6EA")
C_TEXT_SOFT = colors.HexColor("#5F6B76")

LABELS = {"information": "Information", "bavardage": "Bavardage", "bruit": "Bruit", "cri": "Cri"}
MAX_TRANSCRIPT_LINES = 400

# --- Police : une police TrueType du système couvre l'arabe et plus de caractères que la
# police PDF de base (Helvetica, latin seulement). Repli sur Helvetica sinon.
_FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",      # macOS
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/arial.ttf",                                 # Windows
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",            # Linux
]
_FONT_BOLD_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_FONTS: tuple[str, str] | None = None


def _fonts() -> tuple[str, str]:
    """(police normale, police grasse) enregistrées auprès de reportlab."""
    global _FONTS
    if _FONTS is not None:
        return _FONTS
    regular, bold = "Helvetica", "Helvetica-Bold"
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont("SSRegular", path))
                regular = bold = "SSRegular"
                break
            except Exception:
                continue
    if regular == "SSRegular":
        for path in _FONT_BOLD_CANDIDATES:
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont("SSBold", path))
                    bold = "SSBold"
                    break
                except Exception:
                    continue
    if regular != "Helvetica":                    # <b> dans un paragraphe -> police grasse
        addMapping(regular, 0, 0, regular)
        addMapping(regular, 1, 0, bold)
        addMapping(regular, 0, 1, regular)
        addMapping(regular, 1, 1, bold)
    _FONTS = (regular, bold)
    return _FONTS


_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")
_ARABIC = re.compile("[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


def _visual_rtl(text: str) -> str:
    """Le PDF écrit de gauche à droite : une phrase en arabe apparaîtrait à l'envers.
    Avec arabic-reshaper et python-bidi (facultatifs : pip install arabic-reshaper python-bidi),
    les lettres sont aussi liées correctement ; sinon on remet au moins les lettres dans l'ordre."""
    letters = [c for c in text if c.isalpha()]
    if not letters or sum(bool(_ARABIC.match(c)) for c in letters) < len(letters) / 2:
        return text                                       # phrase surtout latine : inchangée
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text[::-1]


def _clean(text) -> str:
    """Texte sûr pour un Paragraph reportlab : sans emoji, arabe remis dans l'ordre, XML échappé."""
    s = _visual_rtl(_EMOJI.sub("", str(text or "")).strip())
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _seconds_label(max_value: float):
    """Format des graduations en secondes : décimales seulement pour les très petites durées
    (sinon « 0 s, 0 s, 1 s, 1 s » quand la séance est courte)."""
    if max_value < 5:
        return lambda v: f"{v:.1f} s"
    return lambda v: f"{v:.0f} s"


def _fmt_duration(seconds: float) -> str:
    seconds = int(round(seconds or 0))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h} h {m:02d} min"
    if m:
        return f"{m} min {s:02d} s"
    return f"{s} s"


# --- Calculs ----------------------------------------------------------------------

def person_stats(history: list[dict]) -> dict[str, dict]:
    """Par personne : nombre de phrases, durées par catégorie, dB moyen et maximal."""
    out: dict[str, dict] = defaultdict(lambda: {"n": 0, "dur": defaultdict(float), "db": []})
    for h in history:
        p = out[h.get("personne", "Inconnu")]
        p["n"] += 1
        p["dur"][h.get("type", "bruit")] += float(h.get("dur", 0.0) or 0.0)
        p["db"].append(float(h.get("dB", 0.0) or 0.0))
    result = {}
    for name, p in out.items():
        total = sum(p["dur"].values())
        result[name] = {
            "n": p["n"],
            "total_s": total,
            "info_s": p["dur"]["information"],
            "bav_s": p["dur"]["bavardage"],
            "autres_s": total - p["dur"]["information"] - p["dur"]["bavardage"],
            "info_pct": 100 * p["dur"]["information"] / total if total else 0.0,
            "bav_pct": 100 * p["dur"]["bavardage"] / total if total else 0.0,
            "db_avg": sum(p["db"]) / len(p["db"]) if p["db"] else 0.0,
            "db_max": max(p["db"]) if p["db"] else 0.0,
        }
    # « Inconnu » en dernier, les autres par temps de parole décroissant
    return dict(sorted(result.items(), key=lambda kv: (kv[0] == "Inconnu", -kv[1]["total_s"])))


def overall(history: list[dict]) -> dict:
    n = len(history)
    by_type = defaultdict(int)
    for h in history:
        by_type[h.get("type", "bruit")] += 1
    dbs = [float(h.get("dB", 0.0) or 0.0) for h in history]
    return {
        "n": n,
        "pct": {k: 100 * by_type[k] / n if n else 0.0 for k in LABELS},
        "db_avg": sum(dbs) / n if n else 0.0,
        "db_max": max(dbs) if dbs else 0.0,
    }


# --- Graphiques ---------------------------------------------------------------------

def _speaking_chart(stats: dict[str, dict], width: float, font: str) -> Drawing:
    """Barres horizontales empilées : temps de parole par personne et par catégorie."""
    names = list(stats.keys())
    n = max(len(names), 1)
    bar_h = 18
    height = 40 + n * (bar_h + 8) + 30
    d = Drawing(width, height)
    chart = HorizontalBarChart()
    chart.x, chart.y = 80, 40
    chart.width, chart.height = width - 110, n * (bar_h + 8)
    # reportlab dessine la 1re catégorie en bas : on inverse pour lire de haut en bas
    rev = list(reversed(names))
    chart.data = [
        [stats[p]["info_s"] for p in rev],
        [stats[p]["bav_s"] for p in rev],
        [max(stats[p]["autres_s"], 0.0) for p in rev],
    ]
    chart.categoryAxis.categoryNames = rev
    chart.categoryAxis.labels.fontName = font
    chart.categoryAxis.labels.fontSize = 9
    chart.categoryAxis.labels.dx = -6
    chart.categoryAxis.style = "stacked"
    chart.valueAxis.valueMin = 0
    chart.valueAxis.labels.fontName = font
    chart.valueAxis.labels.fontSize = 8
    chart.valueAxis.labelTextFormat = _seconds_label(max((s["total_s"] for s in stats.values()), default=0))
    chart.valueAxis.visibleGrid = True
    chart.valueAxis.gridStrokeColor = C_GRID
    chart.bars.strokeWidth = 0
    for i, c in enumerate((C_INFO, C_BAV, C_BRUIT)):
        chart.bars[i].fillColor = c
    chart.barWidth = bar_h
    d.add(chart)

    legend = Legend()
    legend.x, legend.y = 80, 18
    legend.fontName, legend.fontSize = font, 8
    legend.alignment = "right"
    legend.columnMaximum = 1
    legend.deltax = 95
    legend.colorNamePairs = [(C_INFO, "Information"), (C_BAV, "Bavardage"), (C_BRUIT, "Bruit / cri")]
    d.add(legend)
    return d


def _db_chart(history: list[dict], width: float, font: str, silence_db: float | None) -> Drawing:
    """Niveau sonore (dB) de chaque phrase au fil de la séance."""
    height = 170
    d = Drawing(width, height)
    t0 = history[0]["t"]
    pts = [((h["t"] - t0) / 60.0, float(h.get("dB", 0.0) or 0.0)) for h in history]
    if len(pts) == 1:                                     # une seule phrase : petit segment visible
        pts.append((pts[0][0] + 0.01, pts[0][1]))
    plot = LinePlot()
    plot.x, plot.y = 45, 30
    plot.width, plot.height = width - 70, height - 50
    plot.data = [pts]
    plot.lines[0].strokeColor = C_ACCENT
    plot.lines[0].strokeWidth = 1.4
    plot.xValueAxis.valueMin = 0
    plot.xValueAxis.labels.fontName = font
    plot.xValueAxis.labels.fontSize = 8
    span_min = max(p[0] for p in pts)
    if span_min >= 2:
        plot.xValueAxis.labelTextFormat = lambda v: f"{v:.0f} min"
    else:                                                 # séance courte : graduations en secondes
        fmt = _seconds_label(span_min * 60)               # v est en minutes
        plot.xValueAxis.labelTextFormat = lambda v: fmt(v * 60)
    ymax = max(p[1] for p in pts)
    plot.yValueAxis.valueMin = 0
    plot.yValueAxis.valueMax = max(100.0, ymax + 5)
    plot.yValueAxis.labels.fontName = font
    plot.yValueAxis.labels.fontSize = 8
    plot.yValueAxis.labelTextFormat = "%d dB"
    plot.yValueAxis.visibleGrid = True
    plot.yValueAxis.gridStrokeColor = C_GRID
    d.add(plot)
    if silence_db is not None:                            # repère du seuil de silence
        y = plot.y + plot.height * silence_db / plot.yValueAxis.valueMax
        d.add(Line(plot.x, y, plot.x + plot.width, y, strokeColor=C_BRUIT, strokeDashArray=[3, 3],
                   strokeWidth=0.8))
        d.add(String(plot.x + plot.width - 2, y + 3, f"seuil de silence {silence_db:.0f} dB",
                     fontName=font, fontSize=7, fillColor=C_TEXT_SOFT, textAnchor="end"))
    return d


# --- Document -----------------------------------------------------------------------

def build_pdf(history: list[dict], *, app_name: str = "SoundScope", meta: dict | None = None,
              ai_summary: str | None = None, ai_note: str = "", silence_db: float | None = None) -> bytes:
    """Construit le rapport PDF et retourne ses octets.

    history    : phrases ({t, personne, dB, type, texte, dur, ...}), dans l'ordre chronologique
    meta       : {"mode", "started_at", "ended_at"} si connus
    ai_summary : texte du résumé IA (None : section remplacée par `ai_note`)
    """
    from noise_detect import insights

    font, bold = _fonts()
    meta = meta or {}
    history = sorted(history, key=lambda h: h.get("t", 0.0))

    base = getSampleStyleSheet()
    st = {
        "title": ParagraphStyle("t", parent=base["Title"], fontName=bold, fontSize=20, leading=24,
                                textColor=colors.HexColor("#1F2A37"), spaceAfter=4),
        "sub": ParagraphStyle("s", parent=base["Normal"], fontName=font, fontSize=9.5,
                              textColor=C_TEXT_SOFT, alignment=TA_CENTER, spaceAfter=14),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName=bold, fontSize=13, leading=16,
                             textColor=colors.HexColor("#1F2A37"), spaceBefore=14, spaceAfter=6),
        "body": ParagraphStyle("b", parent=base["Normal"], fontName=font, fontSize=10, leading=14),
        "small": ParagraphStyle("sm", parent=base["Normal"], fontName=font, fontSize=8.5, leading=11),
        "soft": ParagraphStyle("so", parent=base["Normal"], fontName=font, fontSize=9, leading=12,
                               textColor=C_TEXT_SOFT),
        "kpi": ParagraphStyle("k", parent=base["Normal"], fontName=bold, fontSize=16, leading=19,
                              alignment=TA_CENTER),
        "kpil": ParagraphStyle("kl", parent=base["Normal"], fontName=font, fontSize=8.5, leading=10,
                               alignment=TA_CENTER, textColor=C_TEXT_SOFT),
    }

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                            title=f"Rapport de séance – {app_name}", author=app_name)
    width = doc.width
    story = []

    # --- En-tête
    started = meta.get("started_at") or (history[0]["t"] if history else time.time())
    ended = meta.get("ended_at") or (history[-1]["t"] + history[-1].get("dur", 0.0) if history else started)
    mode = {"mic": "micro", "file": "fichier audio", "demo": "simulation"}.get(meta.get("mode") or "", "")
    story.append(Paragraph(f"Rapport de séance — {_clean(app_name)}", st["title"]))
    parts = [time.strftime("%d/%m/%Y à %H:%M", time.localtime(started)),
             f"durée {_fmt_duration(ended - started)}", f"{len(history)} phrases analysées"]
    if mode:
        parts.append(f"source : {mode}")
    story.append(Paragraph(" · ".join(parts), st["sub"]))

    if not history:
        story.append(Paragraph("Aucune phrase n'a été enregistrée pendant cette séance.", st["body"]))
        doc.build(story)
        return buf.getvalue()

    data = insights.analyze(history)
    atmo = data["atmosphere"]
    ov = overall(history)
    stats = person_stats(history)

    # --- Chiffres clés
    def kpi(value, label, color=colors.HexColor("#1F2A37")):
        return [Paragraph(f'<font color="{color.hexval()}">{value}</font>', st["kpi"]),
                Paragraph(label, st["kpil"])]

    kpis = [kpi(f"{ov['pct']['information']:.0f} %", "information", C_INFO),
            kpi(f"{ov['pct']['bavardage']:.0f} %", "bavardage", C_BAV),
            kpi(f"{ov['pct']['bruit'] + ov['pct']['cri']:.0f} %", "bruit et cris", C_BRUIT),
            kpi(f"{ov['db_avg']:.0f} dB", "niveau moyen"),
            kpi(f"{ov['db_max']:.0f} dB", "pic sonore")]
    t = Table([[k[0] for k in kpis], [k[1] for k in kpis]], colWidths=[width / 5] * 5)
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, C_GRID), ("LINEAFTER", (0, 0), (-2, -1), 0.6, C_GRID),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8F9FB")),
        ("TOPPADDING", (0, 0), (-1, 0), 9), ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))

    lines = [f"<b>Ambiance :</b> {_clean(atmo.get('label', '—'))}"]
    if data.get("topic"):
        lines.append(f"<b>Sujet détecté :</b> {_clean(data['topic'])}")
    if atmo.get("engagement") is not None and len(history) >= 5:
        lines.append(f"<b>Indice d'engagement :</b> {atmo['engagement']:.0f} / 100 "
                     f"(part d'information pondérée par l'équilibre du temps de parole)")
    if atmo.get("interruptions"):
        lines.append(f"<b>Prises de parole rapprochées (interruptions possibles) :</b> {atmo['interruptions']}")
    for line in lines:
        story.append(Paragraph(line, st["body"]))

    # --- Par personne
    story.append(Paragraph("Statistiques par personne", st["h2"]))
    rows = [["Personne", "Phrases", "Temps de parole", "Information", "Bavardage", "dB moyen", "dB max"]]
    for name, s in stats.items():
        rows.append([_clean(name), str(s["n"]), _fmt_duration(s["total_s"]), f"{s['info_pct']:.0f} %",
                     f"{s['bav_pct']:.0f} %", f"{s['db_avg']:.0f}", f"{s['db_max']:.0f}"])
    t = Table(rows, colWidths=[3.4 * cm, 1.7 * cm, 2.9 * cm, 2.3 * cm, 2.3 * cm, 1.9 * cm, 1.6 * cm],
              repeatRows=1)
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), bold), ("FONTNAME", (0, 1), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF1F5")),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFBFC")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, C_GRID),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))
    story.append(KeepTogether([Paragraph("Temps de parole par catégorie", st["h2"]),
                               _speaking_chart(stats, width, font)]))
    story.append(KeepTogether([Paragraph("Niveau sonore au fil de la séance", st["h2"]),
                               _db_chart(history, width, font, silence_db)]))

    # --- Résumé IA
    story.append(Paragraph("Résumé IA", st["h2"]))
    if ai_summary:
        for para in [p for p in str(ai_summary).split("\n") if p.strip()]:
            para = re.sub(r"^\s*[-*•]\s+", "• ", para)      # puce Markdown (« - texte », « * texte »)
            para = _clean(re.sub(r"^#+\s*", "", para))
            para = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", para)
            story.append(Paragraph(para, st["body"]))
    else:
        story.append(Paragraph(_clean(ai_note or "Résumé IA non demandé."), st["soft"]))

    # --- Analyse automatique (sans IA en ligne)
    if data.get("keywords") or data.get("summary"):
        story.append(Paragraph("Analyse automatique", st["h2"]))
        if data.get("keywords"):
            story.append(Paragraph("<b>Mots qui reviennent :</b> "
                                   + _clean(", ".join(w["mot"] for w in data["keywords"])), st["body"]))
        if data.get("expressions"):
            story.append(Paragraph("<b>Expressions :</b> " + _clean(", ".join(data["expressions"])),
                                   st["body"]))
        if data.get("summary"):
            story.append(Spacer(1, 4))
            story.append(Paragraph("<b>Phrases clés :</b>", st["body"]))
            for s in data["summary"]:
                story.append(Paragraph(f"• <b>{_clean(s['personne'])}</b> : {_clean(s['texte'])}", st["body"]))

    # --- Transcription (annexe)
    story.append(PageBreak())
    story.append(Paragraph("Annexe : transcription", st["h2"]))
    shown = history[-MAX_TRANSCRIPT_LINES:]
    if len(history) > len(shown):
        story.append(Paragraph(f"Les {len(shown)} dernières phrases sur {len(history)}.", st["soft"]))
    rows = [["Heure", "Personne", "Type", "dB", "Texte"]]
    for h in shown:
        rows.append([time.strftime("%H:%M:%S", time.localtime(h["t"])), _clean(h.get("personne", "")),
                     LABELS.get(h.get("type", ""), _clean(h.get("type", ""))), f"{h.get('dB', 0):.0f}",
                     Paragraph(_clean(h.get("texte", "")) or "—", st["small"])])
    t = Table(rows, colWidths=[1.6 * cm, 2.4 * cm, 2.1 * cm, 1.0 * cm, width - 7.1 * cm], repeatRows=1)
    style = [
        ("FONTNAME", (0, 0), (-1, 0), bold), ("FONTNAME", (0, 1), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF1F5")),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, C_GRID),
    ]
    type_color = {"Information": C_INFO, "Bavardage": C_BAV, "Bruit": C_BRUIT, "Cri": C_CRI}
    for i, row in enumerate(rows[1:], start=1):
        if row[2] in type_color:
            style.append(("TEXTCOLOR", (2, i), (2, i), type_color[row[2]]))
    t.setStyle(TableStyle(style))
    story.append(t)

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(C_TEXT_SOFT)
        canvas.drawString(doc_.leftMargin, 1 * cm, f"{app_name} · rapport généré le "
                          + time.strftime("%d/%m/%Y à %H:%M"))
        canvas.drawRightString(A4[0] - doc_.rightMargin, 1 * cm, f"page {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
