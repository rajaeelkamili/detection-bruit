"""Plateforme SoundScope. Lancer : streamlit run app.py"""
import threading
import time
import streamlit as st

from noise_detect import config as C
from noise_detect import insights, llm, voices
from noise_detect.pipeline import run_demo, run_mic
from noise_detect.stats import Tracker
from noise_detect.ui import (CSS, LIGHT_CSS, board_html, insights_html, log_table, next_prev,
                             recording_html, voice_card_html)

st.set_page_config(page_title=C.APP_NAME, page_icon="🎙️", layout="wide")
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

ss = st.session_state
if ss.get("light"):
    st.markdown(f"<style>{LIGHT_CSS}</style>", unsafe_allow_html=True)
PRESENTATION = bool(ss.get("big", False))
if PRESENTATION:
    # Plein écran : on masque menu, barre du haut et onglets
    st.markdown("<style>[data-testid='stSidebar'], [data-testid='stHeader'], "
                "[data-testid='stToolbar'], [data-testid='collapsedControl'], "
                "[data-testid='stSidebarCollapsedControl'] {display:none !important;} "
                ".block-container {padding-top:0.6rem !important; max-width:100% !important;}</style>",
                unsafe_allow_html=True)
    st.button("✖ Quitter le mode présentation", on_click=lambda: ss.__setitem__("big", False))

# ------------------------------------------------------------------ menu de gauche
st.sidebar.markdown(f"## 🎙️ {C.APP_NAME}")
mode = st.sidebar.radio("Source", ["Démo (simulation)", "Micro"])
st.sidebar.toggle("Mode présentation (plein écran)", key="big")
st.sidebar.toggle("☀️ Mode clair", key="light")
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
st.sidebar.text_area("Sujet du moment (mots-clés)", key="topic", height=80,
                     placeholder="ex. relais, transistor, ESP32, échantillonnage")
st.sidebar.multiselect("Animateur (sa parole définit le sujet)", C.SPEAKERS, key="anch")
st.sidebar.checkbox("Vocabulaire du cours IoT (topic_terms.txt)", value=C.USE_LEXICON, key="lex")
st.sidebar.caption("Une phrase est de l'information si elle parle du sujet : mots saisis, parole de "
                   "l'animateur, ou vocabulaire du cours.")
st.sidebar.markdown("---")
st.sidebar.caption("Réglages actuels")
st.sidebar.caption(f"Silence sous {C.SILENCE_DB:.0f} dB · modèle {C.WHISPER_MODEL} · "
                   f"voix : {C.SPEAKER_BACKEND} · langues {', '.join(C.LANGUAGES)}")


# ------------------------------------------------------------------ onglet « Direct »
def _fmt_duree(secondes: float) -> str:
    """Formate une durée en secondes en '2 min 10 s' ou '45 s'."""
    s = int(secondes)
    if s < 60:
        return f"{s} s"
    return f"{s // 60} min {s % 60:02d} s"


from noise_detect.stream_asr import find_model
LIVE_FAST = C.LIVE_CAPTIONS or find_model() is not None


@st.fragment(run_every=0.4 if LIVE_FAST else 1)

def board():
    if "tracker" not in ss:
        st.markdown(
            '<div class="empty-state">'
            '<div class="empty-icon">🎙️</div>'
            '<h3>Prêt à écouter</h3>'
            '<p>Choisissez la source à gauche puis cliquez sur « ▶ Démarrer »<br>'
            'pour analyser qui parle et ce qui se dit.</p></div>',
            unsafe_allow_html=True
        )
        return
    ss.tracker.topic_text = ss.get("topic", "")
    ss.tracker.use_lexicon = ss.get("lex", C.USE_LEXICON)
    ss.tracker.anchors = ss.get("anch", [])
    snap, log = ss.tracker.snapshot()
    labels = ss.tracker.label_counts()
    status = getattr(ss.tracker, "status", "Démo en cours" if mode.startswith("Démo") else "En cours")
    t = ss.tracker
    activity = ("speaking" if getattr(t, "speaking", False)
                else "processing" if getattr(t, "processing", False) or getattr(t, "pending", 0) else None)
    live = getattr(t, "live", None)
    if live and time.time() - live["t"] > 6:                 # texte provisoire périmé
        live = None
    st.markdown(board_html(snap, log, status, getattr(t, "dropped", 0), ss.get("prev"),
                           big=ss.get("big", False), labels=labels, activity=activity,
                           latency=getattr(t, "last_proc_s", None),
                           timing=getattr(t, "timing", None), live=live), unsafe_allow_html=True)
    ss.prev = next_prev(snap, log, labels)

    # --- statistiques par durée : temps de parole + % par durée vs % par phrases ---
    known = {n: s for n, s in snap.items() if n != "Inconnu" and s["n"] > 0}
    if known and not ss.get("big", False):
        with st.expander("⏱️ Statistiques par durée", expanded=True):
            cols = st.columns(len(known))
            for col, (name, s) in zip(cols, known.items()):
                with col:
                    st.markdown(f"**{name}**")
                    st.caption(f"Temps de parole : {_fmt_duree(s['duree_s'])}")
                    st.caption(
                        f"Info — par phrases : {s['info_pct']:.0f} % · par durée : {s['info_dur_pct']:.0f} %"
                    )
                    st.caption(
                        f"Bruit — par phrases : {s['noise_pct']:.0f} % · par durée : {s['bruit_dur_pct']:.0f} %"
                    )

    # --- graphique d'évolution du niveau dB dans le temps (N derniers points) ---
    N_POINTS = 60   # nombre de points affichés par personne
    if not ss.get("big", False):
        hist = ss.tracker.history_copy()
        if hist:
            import pandas as pd
            # construction d'un DataFrame : une colonne par personne, index = heure
            rows = [
                {"heure": r["t"], r["personne"]: r["dB"]}
                for r in hist[-N_POINTS * len(snap):]
                if r["personne"] != "Inconnu"
            ]
            if rows:
                df = pd.DataFrame(rows).groupby("heure").first().reset_index()
                df["heure"] = pd.to_datetime(df["heure"], unit="s").dt.strftime("%H:%M:%S")
                df = df.set_index("heure")
                with st.expander("📈 Évolution du niveau dB dans le temps", expanded=False):
                    st.line_chart(df, height=220)

    # --- journal détaillé + bouton export CSV ---
    if not ss.get("big", False):
        with st.expander("Journal détaillé des analyses"):
            st.markdown(log_table(log), unsafe_allow_html=True)
        # bouton téléchargement CSV (encodage utf-8-sig pour Excel)
        csv_bytes = ss.tracker.to_csv()
        st.download_button(
            label="⬇️ Télécharger le rapport (CSV)",
            data=csv_bytes,
            file_name="rapport_seance.csv",
            mime="text/csv",
        )


# ------------------------------------------------------------------ onglet « Voix de l'équipe »
@st.fragment(run_every=0.5)
def recording_panel():
    rec = ss.get("rec")
    if rec is None:
        st.caption("Choisissez une personne puis « Enregistrer », ou lancez le test rapide.")
        return
    st.markdown(recording_html(rec.snapshot()), unsafe_allow_html=True)


def voices_tab():
    listening = "stop" in ss and not ss.stop.is_set()
    rec = ss.get("rec")
    busy = rec is not None and not rec.done
    st.markdown("### Voix de l'équipe")
    st.caption("Ajoutez, enregistrez ou supprimez une voix ici : plus besoin de toucher au code. "
               "L'enregistrement utilise le micro du PC, comme l'écoute en direct.")
    if listening:
        st.warning("L'écoute est active : cliquez sur « ■ Arrêter » (menu de gauche) avant d'enregistrer une voix.")

    a, b = st.columns([3, 1])
    new = a.text_input("Nouvelle personne", key="new_name", placeholder="Prénom de la nouvelle personne",
                       label_visibility="collapsed")
    if b.button("＋ Ajouter", use_container_width=True):
        try:
            st.success(f"« {voices.add_person(new)} » ajoutée : enregistrez maintenant sa voix.")
        except ValueError as e:
            st.error(str(e))
    seconds = st.slider("Durée de l'enregistrement (secondes)", 15, 40, 25, key="rec_seconds",
                        help="25 secondes de voix variée donnent un bon profil.")

    names = list(C.SPEAKERS)
    cols = st.columns(min(4, max(1, len(names))))
    for i, name in enumerate(names):
        info = voices.profile_info(name)
        with cols[i % len(cols)]:
            st.markdown(voice_card_html(name, i, info), unsafe_allow_html=True)
            x, y = st.columns([3, 1])
            if x.button("🔁 Refaire" if info["exists"] else "🎙️ Enregistrer", key=f"rec_{name}",
                        disabled=listening or busy, use_container_width=True):
                ss.rec = voices.start_enrollment(name, seconds)
                st.rerun()
            with y.popover("🗑️"):
                if st.button("Supprimer sa voix", key=f"delv_{name}", use_container_width=True):
                    voices.delete_profile(name)
                    st.rerun()
                if st.button("Supprimer la personne", key=f"delp_{name}", use_container_width=True):
                    voices.remove_person(name)
                    st.rerun()

    st.markdown("---")
    recording_panel()
    if st.button("🔎 Qui parle ? Test rapide de 5 s", disabled=listening or busy):
        ss.rec = voices.start_quick_test(5)
        st.rerun()


# ------------------------------------------------------------------ onglet « Analyse IA »
@st.fragment(run_every=3)
def insights_view():
    t = ss.get("tracker")
    st.markdown(insights_html(insights.analyze(t.history_copy() if t else [])), unsafe_allow_html=True)


def insights_tab():
    t = ss.get("tracker")
    hist = t.history_copy() if t else []
    st.markdown("### 🧠 Analyse IA de la séance")
    st.caption("Analyse automatique, hors ligne : sujet détecté, mots qui reviennent, phrases clés, "
               "temps de parole de chacun et ambiance générale.")
    insights_view()
    st.download_button("⬇️ Télécharger le résumé (.md)", data=insights.to_markdown(insights.analyze(hist), C.APP_NAME),
                       file_name="resume_seance.md", mime="text/markdown")
    st.markdown("---")
    st.markdown("#### ✨ Résumé rédigé par un modèle de langage — optionnel, en ligne")
    if not llm.available():
        st.info("Pour l'activer gratuitement : créez une clé sur console.groq.com/keys (Groq) ou sur "
                "aistudio.google.com (Google Gemini), puis dans PowerShell avant de lancer l'application : "
                '`$env:GROQ_API_KEY = "votre-clé"` (ou `$env:GEMINI_API_KEY`). '
                "Sans clé, l'analyse ci-dessus reste disponible.")
        return
    prov = llm.provider()
    st.caption(f"Fournisseur détecté : {llm.label(prov)}")
    if prov == "gemini":
        st.warning("Selon les conditions du palier gratuit de Google, les textes envoyés peuvent servir à améliorer "
                   "ses produits : vérifiez avant de l'utiliser avec la voix d'autres personnes.")
    ok = st.checkbox(f"J'ai l'accord des personnes : le texte de la séance sera envoyé à {llm.label(prov)}", key="llm_ok")
    if st.button("✨ Générer le résumé IA", disabled=not ok or not hist):
        with st.spinner("Le modèle rédige le résumé…"):
            try:
                ss.llm_text = llm.summarize(insights.format_transcript(hist))
                ss.llm_model = llm.last_model
            except RuntimeError as e:
                ss.llm_text = None
                st.error(str(e))
    if ss.get("llm_text"):
        st.caption(f"Modèle utilisé : {ss.get('llm_model', '?')}")
        st.markdown(ss.llm_text)


# ------------------------------------------------------------------ assemblage
if PRESENTATION:
    board()
else:
    tab_live, tab_ai, tab_voices = st.tabs(["🎛️ Direct", "🧠 Analyse IA", "🎙️ Voix de l'équipe"])
    with tab_live:
        board()
    with tab_ai:
        insights_tab()
    with tab_voices:
        voices_tab()
