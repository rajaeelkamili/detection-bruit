"""Tableau de bord. Lancer : streamlit run app.py"""
import threading
import streamlit as st
from noise_detect import config as C
from noise_detect.pipeline import run_demo, run_mic
from noise_detect.stats import Tracker

st.set_page_config(page_title="Détection de bruit", layout="wide")
st.title("Système de détection de bruit – Dashboard")

ss = st.session_state
mode = st.sidebar.radio("Source", ["Démo (simulation)", "Micro"])
if st.sidebar.button("Démarrer"):
    if "stop" in ss:
        ss.stop.set()
    ss.tracker, ss.stop = Tracker(C.SPEAKERS), threading.Event()
    target = run_demo if mode.startswith("Démo") else run_mic
    threading.Thread(target=target, args=(ss.tracker, ss.stop), daemon=True).start()
if st.sidebar.button("Arrêter") and "stop" in ss:
    ss.stop.set()


@st.fragment(run_every=1)
def board():
    if "tracker" not in ss:
        st.info("Cliquez sur Démarrer.")
        return
    snap, log = ss.tracker.snapshot()
    st.caption(f"Fenêtres abandonnées (PC trop lent) : {getattr(ss.tracker, 'dropped', 0)}")
    h = st.columns([1, 3, 3, 3])
    h[0].markdown("**Personne**"); h[1].markdown("**KPI : niveau (dB)**")
    h[2].markdown("**Noise (%)**"); h[3].markdown("**Information (%)**")
    for name, s in snap.items():
        c = st.columns([1, 3, 3, 3])
        c[0].markdown(f"### {name}")
        c[1].progress(min(s["db"] / C.MAX_DB, 1.0), text=f'{s["db"]:.0f} dB')
        c[2].progress(s["noise_pct"] / 100, text=f'{s["noise_pct"]:.0f} %')
        c[3].progress(s["info_pct"] / 100, text=f'{s["info_pct"]:.0f} %')
    st.subheader("Dernières analyses")
    rows = ["| Personne | dB | Type | Langue | Texte |", "|---|---|---|---|---|"]
    for r in log[:15]:
        txt = r["texte"].replace("|", "/")
        rows.append(f'| {r["personne"]} | {r["dB"]} | {r["type"]} | {r["langue"]} | {txt} |')
    st.markdown("\n".join(rows))

board()
