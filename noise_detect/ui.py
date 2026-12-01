"""Interface « SoundScope » : HTML + CSS pur (aucun JavaScript, aucune bibliothèque compilée).
Les animations vont de la valeur précédente à la nouvelle (variables CSS --from / --to)."""
import html
import time

from . import config as C

PALETTE = [("#7c5cff", "rgba(124,92,255,.55)"), ("#ff7a59", "rgba(255,122,89,.55)"),
           ("#19b7a6", "rgba(25,183,166,.55)"), ("#f2b01e", "rgba(242,176,30,.55)"),
           ("#ec4899", "rgba(236,72,153,.55)"), ("#38bdf8", "rgba(56,189,248,.55)")]
GREY = ("#8a8f98", "rgba(138,143,152,.45)")
BLUE, PURPLE, RED, ORANGE = "#3b82f6", "#a78bfa", "#ef5b5b", "#f0a020"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&display=swap');
html,body,[data-testid="stAppViewContainer"]{font-family:'Inter',sans-serif !important;}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] *,
[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"],
[data-baseweb="input"] input,[data-baseweb="textarea"] textarea,
.stButton>button{font-family:'Inter',sans-serif !important;}
:root {--w:255,255,255;}
@property --p {syntax:'<number>'; inherits:false; initial-value:0;}
@property --a {syntax:'<number>'; inherits:false; initial-value:0;}
@property --b {syntax:'<number>'; inherits:false; initial-value:0;}
@property --c {syntax:'<number>'; inherits:false; initial-value:0;}
@property --num {syntax:'<integer>'; inherits:false; initial-value:0;}
@property --ang {syntax:'<angle>'; inherits:false; initial-value:0deg;}
@keyframes ringgrow {from {--p:var(--from);} to {--p:var(--to);}}
@keyframes donutgrow {from {--a:var(--fa); --b:var(--fb); --c:var(--fc);} to {--a:var(--ta); --b:var(--tb); --c:var(--tc);}}
@keyframes countup {from {--num:var(--from);} to {--num:var(--to);}}
@keyframes wgrow {from {width:calc(var(--from)*1%);} to {width:calc(var(--to)*1%);}}
@keyframes rise {from {height:0;}}
@keyframes eq {0%,100% {height:18%;} 50% {height:100%;}}
@keyframes pulse {0% {box-shadow:0 0 0 0 var(--pc);} 70% {box-shadow:0 0 0 16px rgba(0,0,0,0);} 100% {box-shadow:0 0 0 0 rgba(0,0,0,0);}}
@keyframes floaty {0%,100% {transform:translateY(0);} 50% {transform:translateY(-4px);}}
@keyframes pop {from {transform:scaleY(.2);} to {transform:scaleY(1);}}
@keyframes flash {0%,100% {opacity:1;} 50% {opacity:.55;}}
@keyframes spin {to {--ang:360deg;}}
@keyframes shimmer {0%,100% {background-position:0% 50%;} 50% {background-position:100% 50%;}}
@keyframes bounce {0%,80%,100% {transform:translateY(0); opacity:.4;} 40% {transform:translateY(-6px); opacity:1;}}
@keyframes pulsedot {0% {box-shadow:0 0 0 0 rgba(46,229,157,.7);} 70% {box-shadow:0 0 0 10px rgba(46,229,157,0);} 100% {box-shadow:0 0 0 0 rgba(46,229,157,0);}}

[data-testid="stAppViewContainer"] {
  background: radial-gradient(1100px 560px at 8% -8%, rgba(124,92,255,.24), transparent 60%),
              radial-gradient(900px 480px at 100% 0%, rgba(25,183,166,.18), transparent 55%),
              radial-gradient(800px 500px at 50% 110%, rgba(255,122,89,.10), transparent 60%), #0b0e17;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"] {background:rgba(18,24,40,.92); border-right:1px solid rgba(var(--w),.08);}
#MainMenu, footer {visibility:hidden;}
.block-container {padding-top:1.1rem; max-width:1320px;}
.stTabs [data-baseweb="tab"] {font-weight:700;}
.stButton>button {border-radius:12px; font-weight:700;}

.hero {display:flex; align-items:center; justify-content:space-between; gap:18px; flex-wrap:wrap; padding:22px 28px;
       border-radius:28px; margin-bottom:16px; border:1px solid rgba(var(--w),.12);
       background:linear-gradient(120deg, rgba(124,92,255,.38), rgba(25,183,166,.24), rgba(255,122,89,.20), rgba(124,92,255,.38));
       background-size:220% 220%; animation:shimmer 12s ease infinite;}
.hero h1 {margin:0; padding:0; font-size:2.15rem; font-weight:900; letter-spacing:-.5px; line-height:1.1;
          background:linear-gradient(270deg,#fff,#c4b5ff,#7be0d3,#ff7a59,#fff); background-size:400% 400%;
          -webkit-background-clip:text; background-clip:text; color:transparent; animation:shimmer 8s ease infinite;}
.hero p {margin:6px 0 0 0; opacity:.82; font-size:.95rem;}
.live {display:inline-flex; gap:9px; align-items:center; padding:8px 16px; border-radius:999px; font-weight:800;
       font-size:.8rem; letter-spacing:.06em; background:rgba(var(--w),.12);}
.live .dot {width:10px; height:10px; border-radius:50%; background:#2ee59d; animation:pulsedot 1.6s infinite;}
.live.off .dot {background:#8a8f98; animation:none;}
.live.err .dot {background:#ef5b5b; animation:none;}

.act {margin-top:8px; font-size:.82rem; font-weight:700; display:inline-flex; align-items:center; gap:8px;
      padding:5px 12px; border-radius:999px; background:rgba(var(--w),.1);}
.dots {display:inline-flex; gap:3px;} .dots i {width:6px; height:6px; border-radius:50%; background:currentColor; animation:bounce 1s infinite;}
.dots i:nth-child(2) {animation-delay:.15s;} .dots i:nth-child(3) {animation-delay:.3s;}
.kpis {display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-bottom:16px;}
.kpi {padding:14px 18px; border-radius:20px; background:rgba(var(--w),.06); border:1px solid rgba(var(--w),.10);
      backdrop-filter:blur(12px); position:relative; overflow:hidden;}
.kpi::after {content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background:var(--k);}
.kpi span {font-size:.72rem; opacity:.7; text-transform:uppercase; letter-spacing:.09em;}
.kpi b {display:block; font-size:2.1rem; line-height:1.15; font-weight:900;}
.cnt {--num:var(--to); animation:countup 1.1s ease-out both; counter-reset:n var(--num);}
.cnt::after {content:counter(n);}
.cnt.pct::after {content:counter(n) " %";}
.cnt.db::after {content:counter(n) " dB";}

.panel {display:grid; grid-template-columns:auto auto 1fr; gap:26px; align-items:center; padding:20px 26px;
        border-radius:26px; background:rgba(var(--w),.05); border:1px solid rgba(var(--w),.10);
        backdrop-filter:blur(12px); margin-bottom:16px;}
@media (max-width:900px) {.panel {grid-template-columns:1fr; justify-items:center;}}
.panel h4 {margin:0 0 4px 0; font-size:1.05rem;} .panel small {opacity:.7;}
.rw {position:relative; width:var(--size); height:var(--size); flex:none;}
.ring {position:absolute; inset:0; border-radius:50%; --p:var(--to);
       background:conic-gradient(var(--rc) calc(var(--p)*1%), rgba(128,128,128,.22) 0);
       -webkit-mask:radial-gradient(farthest-side, transparent calc(100% - 10px), #000 calc(100% - 9px));
       mask:radial-gradient(farthest-side, transparent calc(100% - 10px), #000 calc(100% - 9px));
       animation:ringgrow 1s ease-out both;}
.rnum {position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; line-height:1.05;}
.rnum b {font-size:calc(var(--size)*.27);} .rnum span {font-size:calc(var(--size)*.12); opacity:.7;}
.donut {position:relative; width:var(--size); height:var(--size); flex:none;}
.donut .dn {position:absolute; inset:0; border-radius:50%; --a:var(--ta); --b:var(--tb); --c:var(--tc);
  background:conic-gradient(#3b82f6 0 calc(var(--a)*1%), #a78bfa 0 calc(var(--b)*1%), #ef5b5b 0 calc(var(--c)*1%), #f0a020 0 100%);
  -webkit-mask:radial-gradient(farthest-side, transparent calc(100% - 18px), #000 calc(100% - 17px));
  mask:radial-gradient(farthest-side, transparent calc(100% - 18px), #000 calc(100% - 17px));
  animation:donutgrow 1s ease-out both;}
.donut .dn.empty {background:rgba(128,128,128,.25); animation:none;}
.dleg {display:flex; gap:12px; flex-wrap:wrap; margin-top:8px; font-size:.74rem; font-weight:700;}
.dleg i {display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:5px;}
.hist {display:flex; align-items:flex-end; gap:3px; height:96px; padding:10px 12px 0 12px; border-radius:16px;
       background:rgba(var(--w),.04); border:1px solid rgba(var(--w),.07);}
.hist i {flex:1; border-radius:4px 4px 0 0; min-height:3px; height:calc(var(--h)*1%); background:var(--bc); animation:rise .6s ease-out both;}
.eq {display:inline-flex; gap:3px; align-items:flex-end; height:24px; vertical-align:middle; margin-left:8px;}
.eq i {display:block; width:4px; height:100%; border-radius:2px; background:currentColor; animation:eq .9s ease-in-out infinite;}
.eq i:nth-child(2) {animation-delay:.15s;} .eq i:nth-child(3) {animation-delay:.3s;}
.eq i:nth-child(4) {animation-delay:.45s;} .eq i:nth-child(5) {animation-delay:.6s;}

.grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(225px,1fr)); gap:16px; margin-bottom:16px;}
.pc {position:relative; padding:20px 14px 14px 14px; border-radius:24px; background:rgba(var(--w),.06);
     border:1px solid rgba(var(--w),.10); backdrop-filter:blur(12px);
     display:flex; flex-direction:column; align-items:center; gap:10px; text-align:center;}
.pc.active::before {content:""; position:absolute; inset:-2px; border-radius:26px; padding:2px; pointer-events:none;
     background:conic-gradient(from var(--ang), var(--col), transparent 35%, var(--col) 70%, transparent);
     -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite:xor;
     mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); mask-composite:exclude;
     animation:spin 3s linear infinite;}
.pc.unknown {opacity:.8;}
.av {width:60px; height:60px; border-radius:50%; display:grid; place-items:center; font-size:1.7rem; font-weight:800; color:#fff;}
.pc.active .av {animation:pulse 1.4s ease-out infinite, floaty 2s ease-in-out infinite;}
.nm {font-size:1.2rem; font-weight:800;} .nm small {display:block; font-size:.72rem; font-weight:400; opacity:.65;}
.live2 {position:absolute; top:12px; right:14px; font-size:.7rem; font-weight:800; color:var(--col);}
.stk {width:100%; height:16px; border-radius:8px; overflow:hidden; display:flex; background:rgba(128,128,128,.22);}
.seg {height:100%; width:calc(var(--to)*1%); animation:wgrow 1s ease-out both;}
.leg {width:100%; display:flex; justify-content:space-between; font-size:.78rem; font-weight:700;}
.say {width:100%; min-height:38px; font-size:.82rem; padding:8px 10px; border-radius:12px;
      background:rgba(var(--w),.07); opacity:.92; overflow-wrap:anywhere;}
.awards {display:flex; gap:12px; flex-wrap:wrap; margin-bottom:14px;}
.say.live {font-style:italic; opacity:.85; border:1px dashed var(--col);}
.aw {padding:8px 14px; border-radius:999px; background:rgba(var(--w),.08); font-size:.85rem; font-weight:700;}
.tl {padding:16px 18px; border-radius:22px; background:rgba(var(--w),.05); border:1px solid rgba(var(--w),.08); margin-bottom:16px;}
.tl h4 {margin:0 0 8px 0;}
.tlrow {display:flex; align-items:center; gap:10px; margin:5px 0;}
.tlname {width:90px; flex:none; font-size:.82rem; font-weight:700; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}
.tlcells {flex:1; display:grid; grid-template-columns:repeat(var(--n),1fr); gap:3px;}
.cell {height:20px; border-radius:5px; background:rgba(var(--w),.08);}
.cell.on {background:var(--col); animation:pop .5s ease-out both;}
.cell.on.noise {opacity:.45; box-shadow:inset 0 -4px 0 #ef5b5b;}
.tlfoot {font-size:.72rem; opacity:.65; margin-top:6px;}
.alert {padding:12px 18px; border-radius:16px; background:#ef5b5b; color:#fff; font-weight:800; margin-bottom:12px; animation:flash 1s ease-in-out infinite;}
.err {padding:10px 14px; border-radius:12px; background:rgba(239,91,91,.16); border:1px solid #ef5b5b; margin-bottom:12px;}
.ok {padding:12px 16px; border-radius:14px; background:rgba(46,229,157,.14); border:1px solid #2ee59d; margin-bottom:10px;}
.warn {padding:10px 14px; border-radius:12px; background:rgba(240,160,32,.16); border:1px solid #f0a020; margin-bottom:8px;}
table.log {width:100%; border-collapse:collapse; font-size:.88rem;}
table.log th, table.log td {text-align:left; padding:6px 10px; border-bottom:1px solid rgba(var(--w),.12);}
.badge {padding:2px 10px; border-radius:999px; font-size:.75rem; font-weight:700; color:#fff;}
.b-info {background:#3b82f6;} .b-bruit {background:#ef5b5b;} .b-cri {background:#f0a020;} .b-bav {background:#8b5cf6;}

.vc {position:relative; padding:18px 14px 12px 14px; border-radius:22px; text-align:center; margin-bottom:6px;
     background:rgba(var(--w),.06); border:1px solid rgba(var(--w),.10); backdrop-filter:blur(12px);}
.vc .av {margin:0 auto 8px auto;}
.chip {display:inline-block; padding:3px 12px; border-radius:999px; font-size:.74rem; font-weight:800; margin-top:6px;}
.chip.yes {background:rgba(46,229,157,.2); color:#2ee59d;} .chip.no {background:rgba(var(--w),.1); color:#b8bdc9;}
.script {padding:14px 18px; border-radius:18px; background:rgba(var(--w),.06); border:1px solid rgba(var(--w),.10);}
.script p {margin:6px 0; font-size:1.05rem;} .script b {color:#c4b5ff;}
.lvl {height:14px; border-radius:7px; background:rgba(var(--w),.1); overflow:hidden; margin-top:8px;}
.lvl i {display:block; height:100%; border-radius:7px; width:calc(var(--v)*1%); background:var(--lc); transition:width .3s;}
.kw {display:inline-block; padding:4px 14px; margin:4px; border-radius:999px; font-weight:800;
     background:rgba(var(--w),.08); border:1px solid rgba(var(--w),.12);}
.kw.ex {background:rgba(124,92,255,.18);}
.sum p {margin:6px 0; padding:8px 12px; border-radius:12px; background:rgba(var(--w),.06);}
.big {zoom:1.4;}
.grid {grid-template-columns:repeat(auto-fit,minmax(260px,1fr));}
.alert {border-radius:20px; background:linear-gradient(135deg,#ef5b5b,#d93a3a); animation:flash 2.5s ease-in-out infinite; box-shadow:0 4px 24px rgba(239,91,91,.35);}
.panel,.pc,.kpi,.tl,.vc {box-shadow:0 8px 32px rgba(0,0,0,.25),0 1px 2px rgba(0,0,0,.15); backdrop-filter:blur(20px); -webkit-backdrop-filter:blur(20px);}
.pc {transition:transform .25s ease,box-shadow .25s ease,border-color .25s ease;}
.pc:hover {transform:translateY(-4px); box-shadow:0 12px 40px rgba(124,92,255,.2); border-color:rgba(124,92,255,.3);}
.av {box-shadow:0 4px 12px rgba(0,0,0,.25);}
@media (max-width:600px) {.grid{grid-template-columns:1fr;} .kpis{grid-template-columns:1fr 1fr;} .hero h1{font-size:1.6rem;}}

[data-testid="stSidebar"] h2 {background:linear-gradient(90deg,#7c5cff,#19b7a6); -webkit-background-clip:text; background-clip:text; color:transparent; font-size:1.5rem; font-weight:900; letter-spacing:-.3px; padding-bottom:10px; border-bottom:1px solid rgba(var(--w),.12);}

.stTabs [data-baseweb="tab-list"] {gap:8px; border-bottom:none !important; background:rgba(var(--w),.05); padding:6px; border-radius:16px;}
.stTabs [data-baseweb="tab"] {border-radius:12px !important; padding:8px 20px !important; font-weight:700; border:none !important; background:transparent !important; transition:all .25s ease;}
.stTabs [aria-selected="true"] {background:linear-gradient(135deg,rgba(124,92,255,.25),rgba(25,183,166,.20)) !important; box-shadow:0 2px 12px rgba(124,92,255,.2);}
.stTabs [data-baseweb="tab"]:hover:not([aria-selected="true"]) {background:rgba(var(--w),.08) !important;}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"] {display:none !important;}

.empty-state {text-align:center; padding:60px 30px; border-radius:28px; background:rgba(var(--w),.04); border:1.5px dashed rgba(var(--w),.15); max-width:500px; margin:60px auto;}
.empty-icon {font-size:3.5rem; margin-bottom:12px; animation:floaty 3s ease-in-out infinite;}
.empty-state h3 {margin:0 0 8px; font-size:1.4rem; font-weight:800;}
.empty-state p {opacity:.7; font-size:.95rem; line-height:1.5;}

.vc {transition:transform .25s ease,box-shadow .25s ease;}
.vc:hover {transform:translateY(-3px); box-shadow:0 10px 30px rgba(124,92,255,.15);}

[data-testid="stDownloadButton"] button {background:linear-gradient(135deg,rgba(124,92,255,.15),rgba(25,183,166,.12)) !important; border:1px solid rgba(124,92,255,.3) !important; border-radius:14px !important; font-weight:700; transition:all .25s ease;}
[data-testid="stDownloadButton"] button:hover {background:linear-gradient(135deg,rgba(124,92,255,.25),rgba(25,183,166,.22)) !important; transform:translateY(-2px); box-shadow:0 4px 16px rgba(124,92,255,.2);}

::-webkit-scrollbar {width:8px;}
::-webkit-scrollbar-track {background:rgba(var(--w),.03);}
::-webkit-scrollbar-thumb {background:rgba(var(--w),.15); border-radius:4px;}
::-webkit-scrollbar-thumb:hover {background:rgba(var(--w),.25);}

/* --- Zones acoustiques (mêmes seuils que l'interface React) --- */
.zonebar {display:flex; align-items:center; gap:12px; padding:10px 18px; margin-bottom:14px;
          border-radius:18px; border:1px solid rgba(var(--w),.10); background:rgba(var(--w),.05);
          backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px); font-size:.85rem;}
.zonebar .zdot {width:10px; height:10px; border-radius:50%; background:var(--zc); flex:none;
                box-shadow:0 0 14px var(--zc); animation:flash 2.2s ease-in-out infinite;}
.zonebar b {color:var(--zc); font-weight:800; letter-spacing:.02em;}
.zonebar .zdb {font-weight:800; font-variant-numeric:tabular-nums;}
.zonebar .zhint {margin-left:auto; opacity:.62; font-size:.76rem;}

/* --- Mode scène : plein écran, typographie et cartes agrandies --- */
.stage.big {position:relative; zoom:1.08; max-width:1480px; margin:0 auto;}
.stage.big::before {content:""; position:fixed; inset:-25%; z-index:-1; pointer-events:none;
  background:radial-gradient(circle at 50% 42%, rgba(124,92,255,.30) 0%, rgba(25,183,166,.16) 42%, transparent 62%);
  filter:blur(60px); animation:aurora 9s ease-in-out infinite alternate;}
.stage.big .hero {padding:26px 32px; border-radius:32px;}
.stage.big .hero h1 {font-size:2.9rem;}
.stage.big .kpi b {font-size:2.7rem;}
.stage.big .kpi span {font-size:.78rem;}
.stage.big .kpis {grid-template-columns:repeat(5,minmax(0,1fr));}
.stage.big .grid {grid-template-columns:repeat(auto-fit,minmax(290px,1fr)); gap:20px;}
.stage.big .av {width:76px; height:76px; font-size:2.1rem;}
.stage.big .nm {font-size:1.45rem;}
.stage.big .say {font-size:.95rem; min-height:48px;}
.stage.big .panel {padding:26px 32px; gap:34px;}
.stage.big .zonebar {padding:14px 22px; font-size:1rem;}
@keyframes aurora {0% {transform:translate3d(-3%,-2%,0) scale(1); opacity:.55;}
                   100% {transform:translate3d(3%,2%,0) scale(1.1); opacity:.85;}}
@media (max-width:1100px) {.stage.big .kpis {grid-template-columns:repeat(3,minmax(0,1fr));}}
@media (max-width:700px) {.stage.big {zoom:1;} .stage.big .hero h1 {font-size:1.8rem;}
  .stage.big .kpis {grid-template-columns:repeat(2,minmax(0,1fr));}}

/* --- Treemap proportionnel du temps de parole --- */
.tm {display:flex; gap:8px; min-height:132px; margin-bottom:14px;}
.tmblk {flex:1 1 0; min-width:0; border-radius:18px; padding:14px 16px; display:flex; flex-direction:column;
        justify-content:space-between; color:#fff; overflow:hidden; position:relative;
        box-shadow:0 8px 26px rgba(0,0,0,.18); transition:flex-grow .5s ease; container-type:inline-size;}
.tmblk b {font-size:1.05rem; font-weight:800; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}
.tmblk .tmpct {font-size:clamp(1rem,16cqw,1.9rem); font-weight:900; line-height:1; white-space:nowrap;}
.tmblk small {font-size:.72rem; opacity:.82;}
.tmblk::after {content:""; position:absolute; inset:0; pointer-events:none;
               background:linear-gradient(180deg,rgba(255,255,255,.16),transparent 60%);}
@media (max-width:640px) {.tm {flex-direction:column;} .tmblk {min-height:74px;}}

/* --- Onglet Évaluation de l'identification --- */
.evalhero {display:flex; align-items:center; justify-content:space-between; gap:20px; flex-wrap:wrap;
           padding:22px 26px; border-radius:26px; margin:6px 0 16px;
           border:1px solid rgba(var(--w),.12);
           background:linear-gradient(120deg, rgba(124,92,255,.30), rgba(25,183,166,.18), rgba(255,122,89,.14));}
.evalhero h2 {margin:2px 0 4px; font-size:1.7rem; font-weight:900; letter-spacing:-.4px;}
.evalhero p {margin:0; opacity:.72; font-size:.86rem;}
.evaltag {font-size:.68rem; font-weight:800; letter-spacing:.16em; color:#9fe9dc; text-transform:uppercase;}
.evalgauge {width:118px; height:118px; border-radius:50%; flex:none; position:relative;
            background:conic-gradient(var(--ec) calc(var(--p)*1%), rgba(var(--w),.10) 0);
            display:grid; place-items:center; box-shadow:0 0 40px rgba(46,229,157,.12);}
.evalgauge::before {content:""; position:absolute; inset:11px; border-radius:50%; background:#0b0e17;}
.evalgauge b {position:relative; font-size:1.45rem; font-weight:900; font-variant-numeric:tabular-nums;}
.evalgauge small {position:relative; display:block; text-align:center; font-size:.62rem; opacity:.6; letter-spacing:.08em;}
.evalkpis {display:grid; grid-template-columns:repeat(auto-fit,minmax(125px,1fr)); gap:10px; margin-bottom:16px;}
.evalkpi {padding:14px 16px; border-radius:18px; border:1px solid rgba(var(--w),.10); background:rgba(var(--w),.045);}
.evalkpi span {display:block; font-size:.7rem; letter-spacing:.06em; text-transform:uppercase; opacity:.6;}
.evalkpi b {display:block; font-size:1.55rem; font-weight:900; line-height:1.15; font-variant-numeric:tabular-nums;}
.evalkpi small {display:block; font-size:.7rem; opacity:.55;}
.evalspk {padding:18px 20px; border-radius:20px; border:1px solid rgba(var(--w),.10); background:rgba(var(--w),.04); margin-bottom:16px;}
.evalrow {display:grid; grid-template-columns:34px 110px 1fr 58px minmax(120px,auto); align-items:center; gap:12px; padding:7px 0;}
.evalav {width:34px; height:34px; border-radius:12px; display:grid; place-items:center; font-weight:900; color:#fff;
          background:linear-gradient(135deg,var(--pc),rgba(255,255,255,.18)); box-shadow:0 4px 14px rgba(0,0,0,.18);}
.evalbar {height:9px; border-radius:6px; background:rgba(var(--w),.08); overflow:hidden;}
.evalbar i {display:block; height:100%; border-radius:6px; transition:width .6s ease;}
.evalnum {font-weight:800; font-variant-numeric:tabular-nums; text-align:right;}
.evalrow small {font-size:.72rem; opacity:.6;}
.evalconds {display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; margin-bottom:16px;}
.evalcond {padding:14px 16px; border-radius:18px; border:1px solid rgba(var(--w),.10); background:rgba(var(--w),.045);
           position:relative; overflow:hidden;}
.evalcond::before {content:""; position:absolute; inset:0 auto 0 0; width:4px; background:var(--cc);}
.evalcond .evalcode {font-size:.66rem; font-weight:800; letter-spacing:.12em; opacity:.55;}
.evalcond b {display:block; font-size:.86rem; margin:2px 0 6px;}
.evalcond .evalpct {font-size:1.5rem; font-weight:900; color:var(--cc); line-height:1;}
.evalcond small {display:block; font-size:.68rem; opacity:.55; margin-top:4px;}
.evalcond.good {--cc:#2ee59d;} .evalcond.mid {--cc:#f0a020;} .evalcond.bad {--cc:#ef5b5b;} .evalcond.na {--cc:#8a8f98;}
table.confmat {width:100%; border-collapse:separate; border-spacing:4px; font-size:.78rem;}
table.confmat th {font-weight:700; opacity:.7; padding:4px 6px; text-align:center;}
table.confmat th.rowh {text-align:right;}
table.confmat td {padding:8px 6px; border-radius:8px; text-align:center; font-weight:800;
                  font-variant-numeric:tabular-nums; background:rgba(var(--w),.05);}
.evalnote {font-size:.78rem; opacity:.62; margin:6px 0 14px; line-height:1.5;}
@media (max-width:900px) {.evalrow {grid-template-columns:30px 84px 1fr 48px;} .evalrow small {display:none;}}
"""

# Mode clair : on change la couleur de base (--w) et on corrige les éléments Streamlit natifs.
LIGHT_CSS = """
:root {--w:20,26,48;}
.stApp, [data-testid="stAppViewContainer"] {color:#1b2033;}
[data-testid="stAppViewContainer"] {
  background: radial-gradient(1100px 560px at 8% -8%, rgba(124,92,255,.14), transparent 60%),
              radial-gradient(900px 480px at 100% 0%, rgba(25,183,166,.12), transparent 55%), #f4f6fb !important;}
[data-testid="stSidebar"] {background:rgba(255,255,255,.94) !important; border-right:1px solid rgba(20,26,48,.10) !important;}
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] *, [data-testid="stCaptionContainer"],
.stApp h2, .stApp h3, label, .stTabs [data-baseweb="tab"] {color:#1b2033 !important;}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="base-input"] {
  background:#fff !important; color:#1b2033 !important;}
[data-baseweb="select"] > div {background:#fff !important; color:#1b2033 !important;}
.stButton>button, [data-testid="stBaseButton-secondary"] {
  background:#fff !important; color:#1b2033 !important; border:1px solid rgba(20,26,48,.18) !important;}
[data-testid="stExpander"] {border-color:rgba(20,26,48,.12) !important;}
.hero h1 {background:linear-gradient(90deg,#1b2033,#5b3fd1 55%,#0f8f82); -webkit-background-clip:text; background-clip:text; color:transparent !important;}
.script b {color:#5b3fd1;} .chip.yes {color:#0a8f5b;} .chip.no {color:#5b6275;}
.hero {background:linear-gradient(120deg, rgba(124,92,255,.22), rgba(25,183,166,.16), rgba(255,122,89,.14), rgba(124,92,255,.22)) !important;
       background-size:220% 220% !important;}
.hero h1 {background:linear-gradient(270deg,#1b2033,#5b3fd1,#0f8f82,#c05a20,#1b2033); background-size:400% 400%;
          -webkit-background-clip:text; background-clip:text; color:transparent !important; animation:shimmer 8s ease infinite;}
.panel,.pc,.kpi,.tl,.vc {box-shadow:0 4px 20px rgba(20,26,48,.08),0 1px 3px rgba(20,26,48,.06) !important;}
.pc:hover {box-shadow:0 8px 30px rgba(91,63,209,.12) !important;}
.vc:hover {box-shadow:0 8px 24px rgba(91,63,209,.10) !important;}
[data-testid="stSidebar"] [data-baseweb="textarea"] textarea {background:#f0f2f8 !important; color:#1b2033 !important; border:1px solid rgba(20,26,48,.12) !important;}
[data-testid="stSidebar"] h2 {background:linear-gradient(90deg,#5b3fd1,#0f8f82); -webkit-background-clip:text; background-clip:text; color:transparent !important;}
[data-testid="stDownloadButton"] button {background:linear-gradient(135deg,rgba(91,63,209,.12),rgba(15,143,130,.10)) !important; border:1px solid rgba(91,63,209,.25) !important; color:#1b2033 !important;}
.stTabs [aria-selected="true"] {background:linear-gradient(135deg,rgba(91,63,209,.15),rgba(15,143,130,.12)) !important; box-shadow:0 2px 8px rgba(91,63,209,.12);}
.empty-state {background:rgba(20,26,48,.03); border-color:rgba(20,26,48,.15);}
.evalgauge::before {background:#f4f6fb;}
"""

# Zones acoustiques partagées avec l'interface React : mêmes seuils, mêmes mots.
ZONES = (
    (50.0, "Calme", "🌿", "Salle calme", "#2ee59d"),
    (65.0, "Dialogue", "💬", "Conversation", "#38bdf8"),
    (78.0, "Bruyant", "📢", "Ambiance bruyante", "#f0a020"),
    (float("inf"), "Cris", "🚨", "Trop fort !", "#ef5b5b"),
)


def acoustic_zone(db):
    """Renvoie la zone acoustique correspondant à un niveau en dB."""
    value = max(0.0, float(db or 0))
    for limit, label, emoji, phrase, color in ZONES:
        if value < limit:
            return {"label": label, "emoji": emoji, "phrase": phrase, "color": color, "db": value}
    return {"label": "Cris", "emoji": "🚨", "phrase": "Trop fort !", "color": "#ef5b5b", "db": value}


def level_color(db):
    return acoustic_zone(db)["color"]


def room_label(db):
    zone = acoustic_zone(db)
    return f'{zone["emoji"]} {zone["phrase"]}'



def _pct(v, vmax):
    return max(0.0, min(100.0, 100.0 * v / vmax))


def _esc(x):
    return html.escape(str(x))


def _color_for(name, idx):
    return GREY if name == "Inconnu" else PALETTE[idx % len(PALETTE)]


def _ring(value, prev, color, label, sub, size):
    return (f'<div class="rw" style="--size:{size}px"><div class="ring" '
            f'style="--rc:{color};--from:{_pct(prev, C.MAX_DB):.1f};--to:{_pct(value, C.MAX_DB):.1f}"></div>'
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


def _card(name, idx, s, active, said, prev, live_text=None):
    color, glow = _color_for(name, idx)
    unknown = name == "Inconnu"
    title = "Voix non reconnue" if unknown else _esc(name)
    initial = "?" if unknown else _esc(name[:1].upper())
    empty = s["n"] == 0
    ring = _ring(s["db"], prev.get("db", 0.0), "#888" if empty else level_color(s["db"]),
                 "—" if empty else f'{s["db"]:.0f}', "dB", 84)
    stack = _stack(s["info_pct"], s["noise_pct"], prev.get("info", 0.0), prev.get("noise", 0.0), empty)
    leg = ("" if empty else
           f'<div class="leg"><span style="color:{BLUE}">● Info {s["info_pct"]:.0f} %</span>'
           f'<span style="color:{RED}">● Bruit {s["noise_pct"]:.0f} %</span></div>')
    bubble = _esc(said[:70] + ("…" if len(said) > 70 else "")) if said else \
        ("Rien d'exploitable pour l'instant" if not empty else "En attente…")
    say_cls = "say"
    if live_text:                                          # texte provisoire pendant que la personne parle
        bubble = "✍️ " + _esc(live_text[-90:]) + " …"
        say_cls = "say live"
    live = f'<div class="live2">● PARLE{_eq()}</div>' if active else ""
    sub = "pas encore de données" if empty else f'{s["n"]} phrase(s) analysée(s)'
    cls = "pc" + (" active" if active else "") + (" unknown" if unknown else "")
    return (f'<div class="{cls}" style="--col:{color};--pc:{glow}">{live}'
            f'<div class="av" style="background:linear-gradient(135deg,{color},{glow})">{initial}</div>'
            f'<div class="nm">{title}<small>{sub}</small></div>{ring}{stack}{leg}'
            f'<div class="{say_cls}" dir="auto">{bubble}</div></div>')


def _awards(snap):
    known = {n: s for n, s in snap.items() if n != "Inconnu" and s["n"] > 0}
    if not known:
        return ""
    best_info = max(known.items(), key=lambda kv: kv[1]["info_pct"])
    loudest = max(known.items(), key=lambda kv: kv[1]["db"])
    busiest = max(known.items(), key=lambda kv: kv[1]["n"])
    return ('<div class="awards">'
            f'<div class="aw">🎯 Plus informatif : {_esc(best_info[0])} ({best_info[1]["info_pct"]:.0f} %)</div>'
            f'<div class="aw">🔊 Plus fort : {_esc(loudest[0])} ({loudest[1]["db"]:.0f} dB)</div>'
            f'<div class="aw">💬 Plus actif : {_esc(busiest[0])} ({busiest[1]["n"]})</div></div>')


def _timeline(snap, log, n=30):
    entries = list(reversed(log[:n]))            # ordre chronologique
    if not entries:
        return ""
    rows = ""
    for i, (name, s) in enumerate(snap.items()):
        if name == "Inconnu" and s["n"] == 0:
            continue
        color = _color_for(name, i)[0]
        label = "Inconnu" if name == "Inconnu" else _esc(name)
        cells = ""
        for j, e in enumerate(entries):
            if e["personne"] == name:
                cls = "cell on" + (" noise" if e["type"] != "information" else "")
                tip = _esc(f'{name} · {e["dB"]} dB · {e["type"]}')
                cells += f'<div class="{cls}" title="{tip}" style="animation-delay:{j*30}ms"></div>'
            else:
                cells += '<div class="cell"></div>'
        rows += (f'<div class="tlrow"><div class="tlname" style="color:{color}">{label}</div>'
                 f'<div class="tlcells" style="--n:{len(entries)};--col:{color}">{cells}</div></div>')
    return ('<div class="tl"><h4>🕒 Qui a parlé, et quand</h4>' + rows +
            '<div class="tlfoot">Dernières phrases analysées · case pâle avec trait rouge = bruit ou bavardage</div></div>')


def log_table(log, limit=15):
    if not log:
        return ('<div class="empty-state" style="margin:0;padding:34px 20px">'
                '<div class="empty-icon">🎧</div><h3>Aucune analyse enregistrée</h3>'
                "<p>Démarrez l'écoute et parlez : les phrases analysées apparaîtront ici.</p></div>")
    rows = ""
    for r in log[:limit]:
        badge = {"information": "b-info", "cri": "b-cri", "bavardage": "b-bav"}.get(r["type"], "b-bruit")
        rows += (f'<tr><td>{_esc(r["personne"])}</td><td>{r["dB"]}</td>'
                 f'<td><span class="badge {badge}">{_esc(r["type"])}</span></td>'
                 f'<td>{_esc(r["langue"])}</td>'
                 f'<td dir="auto">{_esc(r["texte"])}</td>'
                 f'<td dir="auto">{_esc(r.get("note", ""))}</td></tr>')
    return ('<table class="log"><tr><th>Personne</th><th>dB</th><th>Type</th><th>Langue</th>'
            f'<th>Texte</th><th>Termes du cours</th></tr>{rows}</table>')


# ------------------------------------------------------------------ indicateurs globaux
def _kpi_values(snap, log, labels=None):
    if labels is None:
        labels = {}
        for r in log:
            labels[r["type"]] = labels.get(r["type"], 0) + 1
    total = sum(labels.values())
    info = labels.get("information", 0)
    bav = labels.get("bavardage", 0)
    noise = labels.get("bruit", 0) + labels.get("cri", 0)
    n = sum(s["n"] for s in snap.values())
    avg = sum(s["db"] * s["n"] for s in snap.values()) / n if n else 0.0
    pi = 100.0 * info / total if total else 0.0
    pb = 100.0 * bav / total if total else 0.0
    pn = 100.0 * noise / total if total else 0.0
    return {"total": total, "info": pi, "bav": pb, "noise": pn, "avg": avg,
            "cum": (pi, pi + pb, pi + pb + pn)}


def next_prev(snap, log, labels=None):
    """Valeurs à mémoriser pour animer la prochaine mise à jour depuis l'état actuel."""
    prev = {n: {"db": s["db"], "info": s["info_pct"], "noise": s["noise_pct"]} for n, s in snap.items()}
    prev["_room"] = {"db": log[0]["dB"] if log else 0.0}
    prev["_kpi"] = _kpi_values(snap, log, labels)
    return prev


def _kpi(label, now, before, kind, color, icon=""):
    return (f'<div class="kpi" style="--k:{color}"><span>{icon + " " if icon else ""}{label}</span>'
            f'<b class="cnt {kind}" style="--from:{int(round(before))};--to:{int(round(now))}"></b></div>')


def _donut(cum, before, size=130):
    a, b, c = cum
    empty = c <= 0 and a <= 0
    fa, fb, fc = before
    cls = "dn empty" if empty else "dn"
    style = (f'--ta:{a:.1f};--tb:{b:.1f};--tc:{c:.1f};--fa:{fa:.1f};--fb:{fb:.1f};--fc:{fc:.1f}')
    return f'<div class="donut" style="--size:{size}px"><div class="{cls}" style="{style}"></div></div>'


def _history(log, n=40):
    entries = list(reversed(log[:n]))
    if not entries:
        return '<div class="hist"></div>'
    cols = {"information": BLUE, "bavardage": PURPLE, "cri": ORANGE}
    bars = "".join(f'<i title="{_esc(e["personne"])} · {e["dB"]} dB · {_esc(e["type"])}" '
                   f'style="--h:{max(4.0, _pct(e["dB"], C.MAX_DB)):.0f};--bc:{cols.get(e["type"], RED)}"></i>'
                   for e in entries)
    return f'<div class="hist">{bars}</div>'


def _activity_html(activity, latency, timing=None, live=None):
    lat = f" · dernière analyse : {latency:.1f} s" if latency else ""
    detail = ""
    if timing and latency:
        detail = (f'<div style="font-size:.72rem;opacity:.75;margin-top:4px">phrase de {timing["audio"]:.1f} s · '
                  f'acoustique {timing["acoustique"]:.1f} s · voix {timing["voix"]:.1f} s · '
                  f'texte {timing["texte"]:.1f} s ({timing["passes"]} passe{"s" if timing["passes"] > 1 else ""})</div>')
    dots = '<span class="dots"><i></i><i></i><i></i></span>'
    if live:
        return (f'<div class="act">{dots} <b>{_esc(live["who"] or "…")}</b> : <span dir="auto">{_esc(live["text"][-70:])}</span> …</div>'
                f'{detail}')
    if activity == "speaking":
        return f'<div class="act">{dots} Voix détectée…{lat}</div>{detail}'
    if activity == "processing":
        return f'<div class="act">{dots} Transcription en cours…{lat}</div>{detail}'
    return f'<div class="act">Prêt{lat}</div>{detail}' if latency else ""


def _hero(running, status, big=False, activity=None, latency=None, timing=None, live=None):
    err = str(status).startswith("ERREUR")
    cls = "live err" if err else ("live" if running else "live off")
    text = "ERREUR" if err else ("EN DIRECT" if running else "À L'ARRÊT")
    return ('<div class="hero"><div>'
            f'<h1>🎙️ {_esc(C.APP_NAME)}</h1>'
            "<p>Qui parle, ce qui se dit, et si cela compte vraiment : information ou bavardage.</p></div>"
            f'<div style="text-align:right"><div class="{cls}"><span class="dot"></span>{text}'
            f'{_eq() if running and not err else ""}</div>'
            f'<p style="font-size:.78rem">{_esc(status)}</p>{_activity_html(activity, latency, timing, live)}</div></div>')


def _zone_bar(db, running, active):
    """Bandeau du mode scène : zone acoustique, niveau et personne qui parle."""
    z = acoustic_zone(db)
    state = "EN DIRECT" if running else "EN PAUSE"
    who = f"{_esc(active)} parle" if active else "en attente de voix"
    return (f'<div class="zonebar" style="--zc:{z["color"]}"><span class="zdot"></span>'
            f'<b>{z["label"]}</b><span class="zdb">{db:.0f} dB</span>'
            f'<span class="zhint">{state} · {who}</span></div>')


def board_html(snap, log, status="En cours", dropped=0, prev=None, big=False, labels=None,
               activity=None, latency=None, timing=None, live=None):
    prev = prev or {}
    active = (live.get("who", "") if live and live.get("who") else (log[0]["personne"] if log else None))
    room_db = log[0]["dB"] if log else 0.0
    running = str(status).startswith(("Écoute", "Démo", "En cours"))
    k = _kpi_values(snap, log, labels)
    pk = prev.get("_kpi") or {"total": 0, "info": 0, "bav": 0, "noise": 0, "avg": 0, "cum": (0, 0, 0)}
    kpis = ('<div class="kpis">'
            + _kpi("Phrases analysées", k["total"], pk["total"], "", "#7c5cff", "📊")
            + _kpi("Information", k["info"], pk["info"], "pct", BLUE, "🎯")
            + _kpi("Bavardage", k["bav"], pk["bav"], "pct", PURPLE, "💬")
            + _kpi("Bruit & cris", k["noise"], pk["noise"], "pct", RED, "🔊")
            + _kpi("Niveau moyen", k["avg"], pk["avg"], "db", "#19b7a6", "📈") + '</div>')
    legend = ('<div class="dleg"><span><i style="background:#3b82f6"></i>Information</span>'
              '<span><i style="background:#a78bfa"></i>Bavardage</span>'
              '<span><i style="background:#ef5b5b"></i>Bruit</span>'
              '<span><i style="background:#f0a020"></i>Cri</span></div>')
    ring_size = 180 if big else 140
    panel = ('<div class="panel">'
             + _ring(room_db, prev.get("_room", {}).get("db", 0.0), level_color(room_db), f"{room_db:.0f}", "dB", ring_size)
             + '<div>' + _donut(k["cum"], pk["cum"]) + legend + '</div>'
             + '<div><h4>' + (room_label(room_db) if log else "🎙️ En attente de son…") + '</h4>'
             + '<small>Niveau des 40 dernières phrases (hauteur = dB, couleur = type)</small>'
             + _history(log) + '</div></div>')
    alert = ('<div class="alert">🚨 Niveau sonore critique : plus de 100 dB !</div>' if room_db >= 100 else "")
    err = (f'<div class="err"><b>Problème :</b> {_esc(status)}</div>' if str(status).startswith("ERREUR") else "")
    said = _last_texts(log)
    cards = "".join(_card(n, i, s, n == active, said.get(n, ""), prev.get(n, {}),
                          live["text"] if live and (live.get("who", "").strip() or (log[0]["personne"] if log else "")) == n.strip() else None)
                    for i, (n, s) in enumerate(snap.items()) if n != "Inconnu" or s["n"] > 0)
    body = (f'{err}{alert}{_hero(running, status, activity=activity, latency=latency, timing=timing, live=live)}'
            f'{kpis}{panel}{_awards(snap)}'
            f'<div class="grid">{cards}</div>{_timeline(snap, log)}')
    if big:
        return f'<div class="stage big">{_zone_bar(room_db, running, active)}{body}</div>'
    return body


# ------------------------------------------------------------------ onglet « Voix de l'équipe »
def voice_card_html(name, idx, info):
    color, glow = _color_for(name, idx)
    chip = (f'<span class="chip yes">✓ Voix enregistrée</span><br><small>Qualité : {_esc(info["quality"])} · '
            f'{_esc(info["engine"])} · {time.strftime("%d/%m %H:%M", time.localtime(info["when"]))}</small>'
            if info["exists"] else '<span class="chip no">✗ Pas encore de voix</span>')
    return (f'<div class="vc"><div class="av" style="background:linear-gradient(135deg,{color},{glow})">{_esc(name[:1].upper())}</div>'
            f'<div class="nm">{_esc(name)}</div>{chip}</div>')


def _script_html():
    from .voices import SCRIPT
    return '<div class="script">' + "".join(f"<p><b>{_esc(t)} :</b> <span dir=\"auto\">{_esc(s)}</span></p>"
                                           for t, s in SCRIPT) + "</div>"


def recording_html(snap):
    """Panneau d'enregistrement : compte à rebours, niveau du micro, texte à lire, résultat."""
    if snap["error"]:
        return f'<div class="err"><b>Enregistrement impossible :</b> {_esc(snap["error"])}</div>'
    if snap["done"]:
        r = snap["result"] or {}
        if snap["kind"] == "enroll":
            warn = "".join(f'<div class="warn">⚠️ {_esc(w)}</div>' for w in r.get("warnings", []))
            return (f'<div class="ok"><b>✓ Voix de {_esc(snap["name"])} enregistrée</b> · qualité : '
                    f'{_esc(r.get("quality", ""))} · niveau {r.get("db", 0):.0f} dB<br>'
                    f'<small>Arrêtez puis relancez l\'écoute pour qu\'elle soit prise en compte.</small></div>{warn}')
        return quick_html(r)
    pct = snap["progress"] * 100
    color = level_color(snap["level_db"])
    ring = _ring(snap["progress"] * C.MAX_DB, snap["progress"] * C.MAX_DB, "#7c5cff",
                 f'{snap["remaining"]:.0f} s', "restantes", 150)
    title = (f'Enregistrement de {_esc(snap["name"])}' if snap["kind"] == "enroll"
             else "Test rapide : dites une phrase")
    script = _script_html() if snap["kind"] == "enroll" else ""
    return (f'<div class="panel" style="grid-template-columns:auto 1fr"><div>{ring}</div><div>'
            f'<h4>🔴 {title} — parlez maintenant</h4><small>Niveau du micro</small>'
            f'<div class="lvl"><i style="--v:{_pct(snap["level_db"], 100):.0f};--lc:{color}"></i></div>'
            f'<small>{pct:.0f} %</small></div></div>{script}')


def quick_html(r):
    """Résultat du test rapide : un score par profil et la décision."""
    if not r:
        return ""
    best = max(r["scores"].values()) if r["scores"] else 0
    rows = ""
    for i, (n, s) in enumerate(r["scores"].items()):
        w = max(0.0, min(100.0, 100.0 * (s + 2) / 8))          # échelle d'affichage indicative
        rows += (f'<div class="tlrow"><div class="tlname" style="color:{_color_for(n, i)[0]}">{_esc(n)}</div>'
                 f'<div class="stk"><div class="seg" style="background:{_color_for(n, i)[0]};--from:0;--to:{w:.0f}"></div></div>'
                 f'<div style="width:60px;text-align:right">{s:.2f}</div></div>')
    who = r["who"]
    if who == "Inconnu":
        rows += ('<div class="tlrow"><div class="tlname" style="color:#9aa3b2">Inconnu</div>'
                 '<div class="stk"><div class="seg" style="background:#9aa3b2;--from:0;--to:100"></div>'
                 '<div style="width:60px;text-align:right">retenu</div></div></div>')
    verdict = (f'<div class="ok"><b>Reconnu : {_esc(who)}</b></div>' if who != "Inconnu" else
               '<div class="warn"><b>Inconnu</b>'
               + (" — son jugé « bruit » par l'analyse acoustique" if r.get("noise") else
                  f" — aucun profil ne dépasse le seuil ({r.get('threshold', 0):.2f})") + '</div>')
    return f'{verdict}<div class="tl"><h4>Score de chaque profil</h4>{rows}</div>'


# ------------------------------------------------------------------ onglet « Analyse IA »
def insights_html(d):
    """Sujet détecté, mots qui reviennent, phrases clés, temps de parole et ambiance de la séance."""
    if not d["n"]:
        return ('<div class="empty-state"><div class="empty-icon">🧠</div>'
                "<h3>Aucune donnée de séance</h3>"
                "<p>Lancez une écoute depuis l'onglet Direct : le sujet détecté, les phrases clés "
                "et l'ambiance de la séance apparaîtront ici.</p></div>")
    a = d["atmosphere"]
    head = ('<div class="panel" style="grid-template-columns:1fr auto"><div><small>Sujet détecté automatiquement</small>'
            f'<h2 style="margin:4px 0">{_esc(d["topic"] or "pas encore de sujet net")}</h2>'
            f'<small>{d["n"]} phrases analysées</small></div>'
            f'<div style="text-align:right"><div class="aw">{_esc(a["label"])}</div>'
            f'<small>{a["info_pct"]:.0f} % information · {a["bav_pct"]:.0f} % bavardage · pic {a["pic_db"]:.0f} dB'
            f'{" · " + str(a["cris"]) + " cri(s)" if a["cris"] else ""}'
f'{" · engagement " + format(a.get("engagement", 0), ".0f") if a.get("engagement") else ""}'
f'{" · " + str(a.get("interruptions", 0)) + " interruption(s)" if a.get("interruptions") else ""}</small></div></div>')
    kws = d["keywords"]
    top = max((w["score"] for w in kws), default=1) or 1
    chips = "".join(f'<span class="kw" style="font-size:{0.85 + 0.9 * w["score"] / top:.2f}rem">{_esc(w["mot"])}</span>'
                    for w in kws)
    chips += "".join(f'<span class="kw ex">{_esc(e)}</span>' for e in d["expressions"])
    words = (f'<div class="tl"><h4>🔑 Ce qui revient le plus</h4>{chips or "<small>Pas encore assez de phrases.</small>"}</div>')
    summ = ""
    if d["summary"]:
        items = "".join(f'<p><b>{_esc(s["personne"])}</b> — <span dir="auto">{_esc(s["texte"])}</span></p>' for s in d["summary"])
        summ = f'<div class="tl sum"><h4>📝 Phrases clés de la séance</h4>{items}</div>'
    total = sum(p["secondes"] for p in d["people"].values()) or 1
    rows = ""
    blocks = ""
    for name, p in d["people"].items():
        idx = list(C.SPEAKERS).index(name) if name in C.SPEAKERS else -1
        color = _color_for(name, idx)[0] if idx >= 0 else GREY[0]
        share = 100 * p["secondes"] / total
        blocks += (f'<div class="tmblk" style="flex-grow:{max(share, 6):.0f};'
                   f'background:linear-gradient(135deg,{color},{color}b3)">'
                   f'<b>{_esc(name)}</b><span class="tmpct">{share:.0f}%</span>'
                   f'<small>{p["secondes"]:.0f} s de parole</small></div>')
        rows += (f'<div class="tlrow"><div class="tlname" style="color:{color}">{_esc(name)}</div>'
                 f'<div class="stk"><div class="seg" style="background:{color};--from:0;--to:{share:.0f}"></div></div>'
                 f'<div style="min-width:230px;font-size:.78rem">{p["secondes"]:.0f} s · {p["information"]} info · '
                 f'{p["bavardage"]} bavardage · <i>{_esc(", ".join(p["mots"]) or "—")}</i></div></div>')
    treemap = f'<div class="tm">{blocks}</div>' if blocks else ""
    people = f'<div class="tl"><h4>🗣️ Temps de parole et mots de chacun</h4>{treemap}{rows}</div>'
    return f"{head}{words}{summ}{people}"


# ------------------------------------------------------------------ onglet « Évaluation »
def _pct_text(value, digits=0):
    return "–" if value is None else f"{value * 100:.{digits}f} %"


def _acc_class(value):
    if value is None:
        return "na"
    if value >= 0.90:
        return "good"
    if value >= 0.75:
        return "mid"
    return "bad"


_ACC_COLOR = {"good": "#2ee59d", "mid": "#f0a020", "bad": "#ef5b5b", "na": "#8a8f98"}


def evaluation_html(summary, by_condition=None, engine="", title="Évaluation de l'identification"):
    """Tableau de bord de l'évaluation : exactitude, EER, FAR/FRR, conditions, confusion."""
    from . import evaluation as ev

    if not summary or not summary.get("n"):
        return ('<div class="empty-state"><div class="empty-icon">📊</div>'
                "<h3>Aucun essai pour l'instant</h3>"
                "<p>Choisissez les conditions puis lancez la première évaluation :<br>"
                "les taux de réussite, l'EER et les confusions apparaîtront ici.</p></div>")

    acc = summary.get("accuracy")
    cls = _acc_class(acc)
    color = _ACC_COLOR[cls]
    engine_txt = f" · moteur {_esc(engine)}" if engine else ""
    n_gen = summary.get("n_genuine", 0)
    n_unk = summary.get("n_unknown", 0)
    gen_word = "vraie voix" if n_gen == 1 else "vraies voix"
    unk_word = "inconnu" if n_unk == 1 else "inconnus"
    hero = (
        '<div class="evalhero">'
        f'<div><span class="evaltag">Évaluation</span><h2>{_esc(title)}</h2>'
        f'<p>{summary["n"]} essais · seuil {summary.get("threshold", 0):.2f}{engine_txt} · '
        f'{n_gen} {gen_word} · {n_unk} {unk_word}</p></div>'
        f'<div class="evalgauge" style="--p:{100 * (acc or 0):.1f};--ec:{color}">'
        f'<div><b>{_pct_text(acc)}</b><small>EXACTITUDE</small></div></div></div>'
    )

    margin = summary.get("margin")
    margin_txt = f"{margin:.2f}" if margin is not None else "–"
    eer_thr = summary.get("eer_threshold")
    eer_thr_txt = f"{eer_thr:.2f}" if eer_thr is not None else "–"
    kpis = (
        '<div class="evalkpis">'
        f'<div class="evalkpi"><span>Réussite</span><b style="color:{color}">{_pct_text(acc)}</b>'
        f'<small>{summary.get("correct", 0)} / {summary["n"]} essais</small></div>'
        f'<div class="evalkpi"><span>EER</span><b>{_pct_text(summary.get("eer"))}</b>'
        f'<small>seuil {eer_thr_txt}</small></div>'
        f'<div class="evalkpi"><span>Vraies voix refusées</span><b>{_pct_text(summary.get("frr"))}</b>'
        f'<small>FRR · {summary.get("n_genuine", 0)} essais</small></div>'
        f'<div class="evalkpi"><span>Inconnus acceptés</span><b>{_pct_text(summary.get("far"))}</b>'
        f'<small>FAR · {summary.get("n_unknown", 0)} essais</small></div>'
        f'<div class="evalkpi"><span>Marge 1er / 2e</span><b>{margin_txt}</b>'
        f'<small>confortable au-dessus de 0,10</small></div></div>'
    )

    # --- une ligne par personne ---
    rows = ""
    per = summary.get("per_speaker") or {}
    for name, d in per.items():
        idx = list(C.SPEAKERS).index(name) if name in C.SPEAKERS else -1
        pc = _color_for(name, idx)[0] if idx >= 0 else GREY[0]
        a = d.get("accuracy")
        wrong = d.get("confused_with") or {}
        rejected = (summary.get("confusion", {}).get(name, {}) or {}).get(ev.UNKNOWN, 0)
        details = []
        if wrong:
            details.append("confondu avec " + ", ".join(f"{k} ({v})" for k, v in wrong.items()))
        if rejected:
            details.append(f"refusé {rejected} fois")
        rank_txt = f"classement {d.get('rank_ok', 0)}/{d.get('rank_n', 0)}"
        detail_txt = " · ".join(details + [rank_txt]) if d.get("rank_n") else " · ".join(details)
        rows += (
            '<div class="evalrow">'
            f'<span class="evalav" style="--pc:{pc}">{_esc(name[:1].upper())}</span>'
            f'<b>{_esc(name)}</b>'
            f'<div class="evalbar"><i style="width:{100 * (a or 0):.0f}%;background:{pc}"></i></div>'
            f'<span class="evalnum">{d.get("ok", 0)}/{d.get("n", 0)}</span>'
            f'<small>{_esc(detail_txt)}</small>'
            '</div>'
        )
    unk = summary.get("unknown") or {}
    if unk.get("n"):
        wrong = unk.get("confused_with") or {}
        detail = ("accepté comme " + ", ".join(f"{k} ({v})" for k, v in wrong.items())
                  if wrong else "toutes les voix étrangères ont été refusées")
        rows += (
            '<div class="evalrow">'
            f'<span class="evalav" style="--pc:{GREY[0]}">?</span>'
            '<b>Inconnus</b>'
            f'<div class="evalbar"><i style="width:{100 * (unk.get("accuracy") or 0):.0f}%;background:{GREY[0]}"></i></div>'
            f'<span class="evalnum">{unk.get("ok", 0)}/{unk.get("n", 0)}</span>'
            f'<small>{_esc(detail)}</small></div>'
        )
    speakers = f'<div class="evalspk">{rows}</div>' if rows else ""

    # --- conditions ---
    conds = ""
    for code, s in (by_condition or {}).items():
        cond = ev.CONDITION_BY_CODE.get(code)
        label = cond.label if cond else code
        a = s.get("accuracy")
        c = _acc_class(a)
        m = s.get("margin")
        m_txt = f"{m:.2f}" if m is not None else "–"
        conds += (
            f'<div class="evalcond {c}"><span class="evalcode">{_esc(code)}</span>'
            f'<b>{_esc(label)}</b><div class="evalpct">{_pct_text(a)}</div>'
            f'<small>{s.get("correct", 0)}/{s.get("n", 0)} · marge {m_txt}</small></div>'
        )
    conds_html = f'<div class="evalconds">{conds}</div>' if conds else ""

    # --- matrice de confusion ---
    names = list(per.keys())
    labels = names + ([ev.UNKNOWN] if unk.get("n") else [])
    m = summary.get("confusion") or {}
    head = "".join(f"<th>{_esc(p)}</th>" for p in labels)
    body = ""
    for true in labels:
        row = m.get(true, {})
        row_total = max(sum(row.values()), 1)
        cells = ""
        for pred in labels:
            v = row.get(pred, 0)
            if not v:
                cells += "<td></td>"
                continue
            alpha = 0.12 + 0.60 * v / row_total
            if pred == true:
                bg = f"rgba(46,229,157,{alpha:.2f})"
            elif pred == ev.UNKNOWN:
                bg = f"rgba(138,143,152,{alpha:.2f})"
            else:
                bg = f"rgba(239,91,91,{alpha:.2f})"
            cells += f'<td style="background:{bg}">{v}</td>'
        body += f'<tr><th class="rowh">{_esc(true)}</th>{cells}</tr>'
    matrix = (f'<div class="tl"><h4>🔀 Matrice de confusion</h4>'
              f'<table class="confmat"><thead><tr><th class="rowh">vrai \\ reconnu</th>{head}</tr></thead>'
              f'<tbody>{body}</tbody></table></div>') if body else ""

    note = (f'<div class="evalnote">EER estimé sur les scores des vraies voix contre tous les autres profils. '
            f'FRR = vraies voix classées « Inconnu » ; FAR = voix inconnues acceptées comme une personne. '
            f'Un essai « bruit » est toujours refusé par l\'étage acoustique et compte comme réussi.</div>')

    return f"{hero}{kpis}{speakers}{conds_html}{matrix}{note}"
