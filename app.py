"""Tableau de bord. Lancer : streamlit run app.py"""
import threading

import streamlit as st

from noise_detect import config as C
from noise_detect.pipeline import run_demo, run_mic
from noise_detect.stats import Tracker
from noise_detect.ui import CSS, board_html, log_table, next_prev

st.set_page_config(page_title="Détection de bruit", page_icon="🎙️", layout="wide")
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
st.title("🎙️ Système de détection de bruit")

ss = st.session_state
mode = st.sidebar.radio("Source", ["Démo (simulation)", "Micro"])
st.sidebar.toggle("Mode présentation (grand écran)", key="big")
c1, c2 = st.sidebar.columns(2)
if c1.button("▶ Démarrer", use_container_width=True):
    if "stop" in ss:
        ss.stop.set()
    ss.tracker, ss.stop = Tracker(C.SPEAKERS), threading.Event()
    target = run_demo if mode.startswith("Démo") else run_mic
    threading.Thread(target=target, args=(ss.tracker, ss.stop), daemon=True).start()
if c2.button("■ Arrêter", use_container_width=True) and "stop" in ss:
    ss.stop.set()
    ss.tracker.status = "Arrêté"

st.sidebar.markdown("---")
st.sidebar.caption("Réglages actuels")
st.sidebar.caption(f"Silence sous {C.SILENCE_DB:.0f} dB · fenêtre {C.WINDOW_S:.0f} s · "
                   f"modèle {C.WHISPER_MODEL} · langues {', '.join(C.LANGUAGES)}")


@st.fragment(run_every=1)
def board():
    if "tracker" not in ss:
        st.info("Choisissez la source à gauche puis cliquez sur « Démarrer ».")
        return
    snap, log = ss.tracker.snapshot()
    status = getattr(ss.tracker, "status", "Démo en cours" if mode.startswith("Démo") else "En cours")
    st.markdown(board_html(snap, log, status, getattr(ss.tracker, "dropped", 0), ss.get("prev"),
                big=ss.get("big", False)),
                unsafe_allow_html=True)
    ss.prev = next_prev(snap, log)
    with st.expander("Journal détaillé des analyses"):
        st.markdown(log_table(log), unsafe_allow_html=True)

board()