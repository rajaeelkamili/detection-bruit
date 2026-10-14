"""Interface animée du tableau de bord : « La salle ».
Rendu en HTML + CSS pur (aucun JavaScript, aucune bibliothèque compilée).
Les animations vont de la valeur précédente à la nouvelle (variables CSS --from / --to)."""
import html
from . import config as C

PALETTE = [("#7c5cff", "rgba(124,92,255,.55)"), ("#ff7a59", "rgba(255,122,89,.55)"),
           ("#19b7a6", "rgba(25,183,166,.55)"), ("#f2b01e", "rgba(242,176,30,.55)")]
GREY = ("#8a8f98", "rgba(138,143,152,.45)")
BLUE, RED = "#2f6fdf", "#e0524d"

CSS = """
@property --p {syntax:'<number>'; inherits:false; initial-value:0;}
@keyframes ringgrow {from {--p:var(--from);} to {--p:var(--to);}}
@keyframes wgrow {from {width:calc(var(--from)*1%);} to {width:calc(var(--to)*1%);}}
@keyframes eq {0%,100% {height:18%;} 50% {height:100%;}}
@keyframes pulse {0% {box-shadow:0 0 0 0 var(--pc);} 70% {box-shadow:0 0 0 16px rgba(0,0,0,0);} 100% {box-shadow:0 0 0 0 rgba(0,0,0,0);}}
@keyframes floaty {0%,100% {transform:translateY(0);} 50% {transform:translateY(-4px);}}
@keyframes pop {from {transform:scaleY(.2);} to {transform:scaleY(1);}}
@keyframes flash {0%,100% {opacity:1;} 50% {opacity:.55;}}
.top {display:flex; gap:22px; align-items:center; flex-wrap:wrap; padding:18px 22px; border-radius:22px;
      background:linear-gradient(135deg, rgba(124,92,255,.18), rgba(25,183,166,.14)); margin-bottom:16px;}
.top h3 {margin:0; font-size:1.5rem;} .top p {margin:2px 0 0 0; opacity:.8;}
.rw {position:relative; width:var(--size); height:var(--size); flex:none;}
.ring {position:absolute; inset:0; border-radius:50%; --p:var(--to);
       background:conic-gradient(var(--c) calc(var(--p)*1%), rgba(128,128,128,.22) 0);
       -webkit-mask:radial-gradient(farthest-side, transparent calc(100% - 10px), #000 calc(100% - 9px));
       mask:radial-gradient(farthest-side, transparent calc(100% - 10px), #000 calc(100% - 9px));
       animation:ringgrow 1s ease-out both;}
.rnum {position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; line-height:1.05;}
.rnum b {font-size:calc(var(--size)*.27);} .rnum span {font-size:calc(var(--size)*.12); opacity:.7;}
.eq {display:inline-flex; gap:3px; align-items:flex-end; height:24px; vertical-align:middle; margin-left:8px;}
.eq i {display:block; width:4px; height:100%; border-radius:2px; background:currentColor; animation:eq .9s ease-in-out infinite;}
.eq i:nth-child(2) {animation-delay:.15s;} .eq i:nth-child(3) {animation-delay:.3s;}
.eq i:nth-child(4) {animation-delay:.45s;} .eq i:nth-child(5) {animation-delay:.6s;}
.grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(215px,1fr)); gap:14px; margin-bottom:16px;}
.pc {position:relative; padding:18px 14px 14px 14px; border-radius:20px; background:rgba(128,128,128,.09);
     border:2px solid transparent; display:flex; flex-direction:column; align-items:center; gap:10px; text-align:center;}
.pc.active {border-color:var(--col); background:rgba(128,128,128,.14);}
.pc.unknown {opacity:.8;}
.av {width:58px; height:58px; border-radius:50%; display:grid; place-items:center; font-size:1.6rem; font-weight:800; color:#fff;}
.pc.active .av {animation:pulse 1.4s ease-out infinite, floaty 2s ease-in-out infinite;}
.nm {font-size:1.2rem; font-weight:800;} .nm small {display:block; font-size:.72rem; font-weight:400; opacity:.65;}
.live {position:absolute; top:10px; right:12px; font-size:.7rem; font-weight:800; color:var(--col);}
.stk {width:100%; height:16px; border-radius:8px; overflow:hidden; display:flex; background:rgba(128,128,128,.22);}
.seg {height:100%; width:calc(var(--to)*1%); animation:wgrow 1s ease-out both;}
.leg {width:100%; display:flex; justify-content:space-between; font-size:.78rem; font-weight:700;}
.say {width:100%; min-height:38px; font-size:.82rem; padding:8px 10px; border-radius:12px;
      background:rgba(128,128,128,.14); opacity:.9; overflow-wrap:anywhere;}
.awards {display:flex; gap:12px; flex-wrap:wrap; margin-bottom:14px;}
.aw {padding:8px 14px; border-radius:999px; background:rgba(128,128,128,.12); font-size:.85rem; font-weight:700;}
.tl {padding:14px 16px; border-radius:20px; background:rgba(128,128,128,.09); margin-bottom:16px;}
.tl h4 {margin:0 0 8px 0;}
.tlrow {display:flex; align-items:center; gap:10px; margin:5px 0;}
.tlname {width:90px; flex:none; font-size:.82rem; font-weight:700; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}
.tlcells {flex:1; display:grid; grid-template-columns:repeat(var(--n),1fr); gap:3px;}
.cell {height:20px; border-radius:5px; background:rgba(128,128,128,.14);}
.cell.on {background:var(--col); animation:pop .5s ease-out both;}
.cell.on.noise {opacity:.45; box-shadow:inset 0 -4px 0 #e0524d;}
.tlfoot {font-size:.72rem; opacity:.65; margin-top:6px;}
.alert {padding:12px 18px; border-radius:16px; background:#e0524d; color:#fff; font-weight:800;
        margin-bottom:12px; animation:flash 1s ease-in-out infinite;}
.stage {color:#f1f3f8; padding:22px 24px; border-radius:26px;
         background:radial-gradient(circle at 15% 0%, #222c52 0%, #0d111c 65%);}
.stage .top {background:linear-gradient(135deg, rgba(124,92,255,.35), rgba(25,183,166,.25));}
.big {zoom:1.4;}
.err {padding:10px 14px; border-radius:12px; background:rgba(224,82,77,.15); border:1px solid #e0524d; margin-bottom:12px;}
table.log {width:100%; border-collapse:collapse; font-size:.88rem;}
table.log th, table.log td {text-align:left; padding:6px 10px; border-bottom:1px solid rgba(128,128,128,.25);}
.badge {padding:2px 10px; border-radius:999px; font-size:.75rem; font-weight:700; color:#fff;}
.b-info {background:#2f6fdf;} .b-bruit {background:#e0524d;} .b-cri {background:#f0a020;} .b-bav {background:#8a63d2;}
"""


def level_color(db):
    return "#2e9e5b" if db < 50 else ("#f0a020" if db < 100 else RED)


def room_label(db):
    if db < 50:
        return "🌿 Salle calme"
    if db < 75:
        return "💬 Conversation"
    if db < 100:
        return "📢 Ambiance bruyante"
    return "🚨 Trop fort !"


def _pct(v, vmax):
    return max(0.0, min(100.0, 100.0 * v / vmax))


def _ring(value, prev, color, label, sub, size):
    return (f'<div class="rw" style="--size:{size}px"><div class="ring" '
            f'style="--c:{color};--from:{_pct(prev, C.MAX_DB):.1f};--to:{_pct(value, C.MAX_DB):.1f}"></div>'
            f'<div class="rnum"><b>{label}</b><span>{sub}</span></div></div>')


def _eq():
    return '<span class="eq">' + "<i></i>" * 5 + "</span>"


def _stack(info, noise, p_info, p_noise, empty):
    if empty:
        return '<div class="stk"></div>'
    return ('<div class="stk">'
            f'<div class="seg" style="background:{BLUE};--from:{p_info:.1f};--to:{info:.1f}"></div>'
            f'<div class="seg" style="background:{RED};--from:{p_noise:.1f};--to:{noise:.1f}"></div></div>')


def _last_texts(log):
    out = {}
    for r in log:                      # le journal est trié du plus récent au plus ancien
        if r["personne"] not in out and r["texte"].strip():
            out[r["personne"]] = r["texte"].strip()
    return out


def _card(name, idx, s, active, said, prev):
    color, glow = GREY if name == "Inconnu" else PALETTE[idx % len(PALETTE)]
    unknown = name == "Inconnu"
    title = "Voix non reconnue" if unknown else html.escape(name)
    initial = "?" if unknown else html.escape(name[:1].upper())
    empty = s["n"] == 0
    ring = _ring(s["db"], prev.get("db", 0.0), "#888" if empty else level_color(s["db"]),
                 "—" if empty else f'{s["db"]:.0f}', "dB", 84)
    stack = _stack(s["info_pct"], s["noise_pct"], prev.get("info", 0.0), prev.get("noise", 0.0), empty)
    leg = ("" if empty else
           f'<div class="leg"><span style="color:{BLUE}">● Info {s["info_pct"]:.0f} %</span>'
           f'<span style="color:{RED}">● Bruit {s["noise_pct"]:.0f} %</span></div>')
    bubble = html.escape(said[:70] + ("…" if len(said) > 70 else "")) if said else \
        ("Rien d'exploitable pour l'instant" if not empty else "En attente…")
    live = f'<div class="live">● PARLE{_eq()}</div>' if active else ""
    sub = "pas encore de données" if empty else f'{s["n"]} fenêtre(s) analysée(s)'
    cls = "pc" + (" active" if active else "") + (" unknown" if unknown else "")
    return (f'<div class="{cls}" style="--col:{color};--pc:{glow}">{live}'
            f'<div class="av" style="background:{color}">{initial}</div>'
            f'<div class="nm">{title}<small>{sub}</small></div>{ring}{stack}{leg}'
            f'<div class="say" dir="auto">{bubble}</div></div>')


def _awards(snap):
    known = {n: s for n, s in snap.items() if n != "Inconnu" and s["n"] > 0}
    if not known:
        return ""
    best_info = max(known.items(), key=lambda kv: kv[1]["info_pct"])
    loudest = max(known.items(), key=lambda kv: kv[1]["db"])
    busiest = max(known.items(), key=lambda kv: kv[1]["n"])
    return ('<div class="awards">'
            f'<div class="aw">🎯 Plus informatif : {html.escape(best_info[0])} ({best_info[1]["info_pct"]:.0f} %)</div>'
            f'<div class="aw">🔊 Plus fort : {html.escape(loudest[0])} ({loudest[1]["db"]:.0f} dB)</div>'
            f'<div class="aw">💬 Plus actif : {html.escape(busiest[0])} ({busiest[1]["n"]})</div></div>')

def _timeline(snap, log, n=30):
    entries = list(reversed(log[:n]))            # ordre chronologique
    if not entries:
        return ""
    rows = ""
    for i, (name, s) in enumerate(snap.items()):
        if name == "Inconnu" and s["n"] == 0:
            continue
        color = GREY[0] if name == "Inconnu" else PALETTE[i % len(PALETTE)][0]
        label = "Inconnu" if name == "Inconnu" else html.escape(name)
        cells = ""
        for e in entries:
            if e["personne"] == name:
                cls = "cell on" + (" noise" if e["type"] != "information" else "")
                tip = html.escape(f'{name} · {e["dB"]} dB · {e["type"]}')
                cells += f'<div class="{cls}" title="{tip}"></div>'
            else:
                cells += '<div class="cell"></div>'
        rows += (f'<div class="tlrow"><div class="tlname" style="color:{color}">{label}</div>'
                 f'<div class="tlcells" style="--n:{len(entries)};--col:{color}">{cells}</div></div>')
    return ('<div class="tl"><h4>🕒 Qui a parlé, et quand</h4>' + rows +
            '<div class="tlfoot">Dernières fenêtres analysées (3 s chacune) · '
            'case pâle avec trait rouge = bruit</div></div>')

def log_table(log, limit=15):
    if not log:
        return "<p>Aucune analyse pour l'instant.</p>"
    rows = ""
    for r in log[:limit]:
        badge = {"information": "b-info", "cri": "b-cri", "bavardage": "b-bav"}.get(r["type"], "b-bruit")
        rows += (f'<tr><td>{html.escape(str(r["personne"]))}</td><td>{r["dB"]}</td>'
                 f'<td><span class="badge {badge}">{html.escape(r["type"])}</span></td>'
                 f'<td>{html.escape(str(r["langue"]))}</td>'
                 f'<td dir="auto">{html.escape(r["texte"])}</td>'
                 f'<td dir="auto">{html.escape(r.get("note", ""))}</td></tr>')
    return ('<table class="log"><tr><th>Personne</th><th>dB</th><th>Type</th><th>Langue</th>'
            f'<th>Texte</th><th>Termes du cours</th></tr>{rows}</table>')


def next_prev(snap, log):
    """Valeurs à mémoriser pour animer la prochaine mise à jour depuis l'état actuel."""
    prev = {n: {"db": s["db"], "info": s["info_pct"], "noise": s["noise_pct"]} for n, s in snap.items()}
    prev["_room"] = {"db": log[0]["dB"] if log else 0.0}
    return prev


def board_html(snap, log, status="En cours", dropped=0, prev=None, big=False):
    prev = prev or {}
    active = log[0]["personne"] if log else None
    total = sum(s["n"] for s in snap.values())
    room_db = log[0]["dB"] if log else 0.0
    running = str(status).startswith(("Écoute", "Démo", "En cours"))
    top = ('<div class="top">'
           + _ring(room_db, prev.get("_room", {}).get("db", 0.0), level_color(room_db),
                   f"{room_db:.0f}", "dB", 130)
           + f'<div><h3>{room_label(room_db) if log else "🎙️ En attente de son…"}'
             f'{_eq() if running else ""}</h3>'
             f'<p>{html.escape(str(status))} · {total} fenêtre(s) analysée(s) · {dropped} abandonnée(s)</p>'
             f'<p style="font-size:.8rem">Repères : calme &lt; 50 dB · bruyant &gt; 100 dB</p></div></div>')
    err = (f'<div class="err"><b>Problème :</b> {html.escape(str(status))}</div>'
           if str(status).startswith("ERREUR") else "")
    alert = ('<div class="alert">🚨 Niveau sonore critique : plus de 100 dB !</div>'
             if room_db >= 100 else "")
    said = _last_texts(log)
    cards = "".join(_card(n, i, s, n == active, said.get(n, ""), prev.get(n, {}))
                    for i, (n, s) in enumerate(snap.items()) if n != "Inconnu" or s["n"] > 0)
    body = f'{err}{alert}{top}{_awards(snap)}<div class="grid">{cards}</div>{_timeline(snap, log)}'
    return f'<div class="stage big">{body}</div>' if big else body