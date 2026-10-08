"""Rendu HTML du tableau de bord (sans pandas ni composants compilés)."""
import html
from . import config as C

CSS = """
.hdr, .row {display:grid; grid-template-columns:150px 1fr 1fr 1fr; gap:16px; align-items:center;}
.hdr {padding:4px 14px; font-weight:700; font-size:0.95rem; opacity:0.85;}
.row {padding:12px 14px; margin:6px 0; border-radius:14px; border:2px solid transparent;
      background:rgba(128,128,128,0.07);}
.row.active {border-color:#4c8bf5; background:rgba(76,139,245,0.10);}
.row.unknown {opacity:0.75; font-style:italic;}
.who {font-size:1.35rem; font-weight:700;}
.who small {display:block; font-size:0.72rem; font-weight:400; opacity:0.7;}
.trk {position:relative; height:30px; border-radius:8px; background:rgba(128,128,128,0.22); overflow:hidden;}
.fill {height:100%; border-radius:8px; transition:width 0.6s ease;}
.mk {position:absolute; top:0; bottom:0; width:0; border-left:2px dashed rgba(128,128,128,0.9);}
.lbl {position:absolute; left:10px; top:0; line-height:30px; font-weight:700; font-size:0.9rem;
      color:#fff; text-shadow:0 0 3px rgba(0,0,0,0.75);}
.scale {position:relative; height:16px; font-size:0.7rem; opacity:0.7;}
.scale span {position:absolute; transform:translateX(-50%);}
.cards {display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:6px 0 14px 0;}
.card {padding:10px 14px; border-radius:12px; background:rgba(128,128,128,0.10);}
.card b {display:block; font-size:1.4rem;} .card span {font-size:0.75rem; opacity:0.75;}
.err {padding:10px 14px; border-radius:12px; background:rgba(214,69,69,0.15); border:1px solid #d64545;}
table.log {width:100%; border-collapse:collapse; font-size:0.9rem;}
table.log th, table.log td {text-align:left; padding:6px 10px; border-bottom:1px solid rgba(128,128,128,0.25);}
.badge {padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:700; color:#fff;}
.b-info {background:#2f6fdf;} .b-bruit {background:#d64545;}
"""

BLUE, RED = "#2f6fdf", "#d64545"


def level_color(db):
    return "#2e9e5b" if db < 50 else ("#f0a020" if db < 100 else RED)


def bar(value, vmax, color, label, marks=()):
    pct = max(0.0, min(100.0, 100.0 * value / vmax))
    mk = "".join(f'<div class="mk" style="left:{100.0 * m / vmax:.1f}%"></div>' for m in marks)
    return (f'<div class="trk"><div class="fill" style="width:{pct:.1f}%;background:{color}"></div>'
            f'{mk}<span class="lbl">{html.escape(label)}</span></div>')


def _scale():
    ticks = "".join(f'<span style="left:{100.0 * v / C.MAX_DB:.1f}%">{v}</span>' for v in (0, 50, 100))
    return f'<div class="scale">{ticks}</div>'


def _row(name, s, active):
    cls = "row" + (" active" if active else "") + (" unknown" if name == "Inconnu" else "")
    title = "Voix non reconnue" if name == "Inconnu" else html.escape(name)
    if s["n"] == 0:
        sub = "pas encore de données"
        cols = [bar(0, C.MAX_DB, "#888", "—", (50, 100)), bar(0, 100, "#888", "—"), bar(0, 100, "#888", "—")]
    else:
        sub = f'{s["n"]} fenêtre(s) analysée(s)'
        cols = [bar(s["db"], C.MAX_DB, level_color(s["db"]), f'{s["db"]:.0f} dB', (50, 100)),
                bar(s["noise_pct"], 100, RED, f'{s["noise_pct"]:.0f} %'),
                bar(s["info_pct"], 100, BLUE, f'{s["info_pct"]:.0f} %')]
    return (f'<div class="{cls}"><div class="who">{title}<small>{sub}</small></div>'
            f'{cols[0]}{cols[1]}{cols[2]}</div>')


def _log_table(log, limit=10):
    if not log:
        return "<p>Aucune analyse pour l'instant.</p>"
    rows = ""
    for r in log[:limit]:
        badge = "b-info" if r["type"] == "information" else "b-bruit"
        rows += (f'<tr><td>{html.escape(str(r["personne"]))}</td><td>{r["dB"]}</td>'
                 f'<td><span class="badge {badge}">{html.escape(r["type"])}</span></td>'
                 f'<td>{html.escape(str(r["langue"]))}</td>'
                 f'<td dir="auto">{html.escape(r["texte"])}</td></tr>')
    return ('<table class="log"><tr><th>Personne</th><th>dB</th><th>Type</th><th>Langue</th>'
            f'<th>Texte</th></tr>{rows}</table>')


def board_html(snap, log, status="En cours", dropped=0):
    active = log[0]["personne"] if log else None
    total = sum(s["n"] for s in snap.values())
    info = sum(s["info_pct"] * s["n"] / 100 for s in snap.values())
    info_pct = 100 * info / total if total else 0
    last_db = f'{log[0]["dB"]:.0f} dB' if log else "—"
    cards = (f'<div class="cards">'
             f'<div class="card"><span>Qui parle</span><b>{html.escape(str(active)) if active else "—"}</b></div>'
             f'<div class="card"><span>Dernier niveau</span><b>{last_db}</b></div>'
             f'<div class="card"><span>Information (global)</span><b>{info_pct:.0f} %</b></div>'
             f'<div class="card"><span>Fenêtres : analysées / abandonnées</span><b>{total} / {dropped}</b></div>'
             f'</div>')
    err = ""
    if str(status).startswith("ERREUR"):
        err = f'<div class="err"><b>Problème :</b> {html.escape(str(status))}</div>'
    head = ('<div class="hdr"><div>Personne</div><div>KPI : niveau (dB)</div>'
            '<div>Noise (%)</div><div>Information (%)</div></div>'
            f'<div class="hdr"><div></div>{_scale()}<div></div><div></div></div>')
    rows = "".join(_row(n, s, n == active) for n, s in snap.items() if n != "Inconnu" or s["n"] > 0)
    return (f'<p style="opacity:.75;margin:0 0 6px 0">État : {html.escape(str(status))} '
            f'· repères en pointillés : 50 dB et 100 dB</p>{err}{cards}{head}{rows}'
            f'<h4 style="margin-top:22px">Dernières analyses</h4>{_log_table(log)}')