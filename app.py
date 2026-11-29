"""Plateforme SoundScope. Lancer : streamlit run app.py"""
import threading
import time
import streamlit as st

from noise_detect import config as C
from noise_detect import insights, llm, voices
from noise_detect.pipeline import run_demo, run_demo_audio, run_mic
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
mode = st.sidebar.radio("Source", ["Démo (simulation)", "Démo (fichier audio)", "Micro"])
audio_file = None
if mode.startswith("Démo (fichier"):
    audio_file = st.sidebar.file_uploader("Fichier audio (WAV 16 kHz)", type=["wav", "flac"])
st.sidebar.toggle("Mode présentation (plein écran)", key="big")
st.sidebar.toggle("☀️ Mode clair", key="light")
st.sidebar.checkbox("✅ Accord des personnes pour analyser leur voix", value=True, key="consent")
c1, c2 = st.sidebar.columns(2)
if c1.button("▶ Démarrer", use_container_width=True, disabled=not ss.get("consent", True)):
    if "stop" in ss:
        ss.stop.set()
    ss.tracker, ss.stop = Tracker(C.SPEAKERS), threading.Event()
    if mode.startswith("Démo (fichier"):
        import tempfile, os
        if audio_file is None:
            st.sidebar.error("Choisissez un fichier audio.")
        else:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            tmp.write(audio_file.read())
            tmp.close()
            ss.audio_tmp = tmp.name
            threading.Thread(target=run_demo_audio, args=(ss.tracker, ss.stop, ss.audio_tmp), daemon=True).start()
    elif mode.startswith("Démo"):
        threading.Thread(target=run_demo, args=(ss.tracker, ss.stop), daemon=True).start()
    else:
        threading.Thread(target=run_mic, args=(ss.tracker, ss.stop), daemon=True).start()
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

with st.sidebar.expander("🎚️ Étalonnage du micro", expanded=False):
    co = st.number_input("Offset dB (CALIB_OFFSET_DB)", value=float(C.CALIB_OFFSET_DB), step=1.0, format="%.1f")
    sd = st.number_input("Seuil de silence (SILENCE_DB)", value=float(C.SILENCE_DB), step=1.0, format="%.1f")
    if st.button("💾 Appliquer l'étalonnage", use_container_width=True):
        voices.apply_calibration(co, sd)
        st.success("Étalonnage enregistré dans profiles/calibration.json.")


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
        with st.expander("🚀 Premiers pas", expanded=True):
            st.markdown("1. Enregistrez les voix dans l'onglet « Voix de l'équipe ».\n"
                        "2. Étalez le micro dans « 🎚️ Étalonnage ».\n"
                        "3. Démarrez en mode Démo pour tester sans micro.\n"
                        "4. Exportez le rapport CSV à la fin de la séance.")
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
    # --- notifications ---
    try:
        loud = [n for n, s in snap.items() if n != "Inconnu" and s["db"] >= 100]
        if loud:
            st.warning("⚠️ Niveau élevé (≥ 100 dB) : " + ", ".join(loud))
        total_n = sum(s["n"] for s in snap.values() if s["n"] > 0)
        if total_n >= 5:
            dom = max(((n, s["n"]) for n, s in snap.items() if n != "Inconnu"), key=lambda x: x[1], default=None)
            if dom and dom[1] / total_n > 0.6:
                st.info(f"📊 « {dom[0]} » domine la parole ({dom[1]}/{total_n} phrases).")
    except Exception:
        pass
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
        anon = st.checkbox("Anonymiser les noms à l'export (Locuteur A, B, …)", key="anon_export")
        if anon:
            import io
            import pandas as pd
            df = pd.read_csv(io.BytesIO(csv_bytes))
            mapping = {n: f"Locuteur {chr(65 + i)}" for i, n in enumerate(sorted({r["personne"] for r in ss.tracker.history_copy() if r["personne"] != "Inconnu"}))}
            df["personne"] = df["personne"].map(lambda x: mapping.get(x, x))
            csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="⬇️ Télécharger le rapport (CSV)",
            data=csv_bytes,
            file_name="rapport_seance.csv",
            mime="text/csv",
        )
        if st.button("💾 Sauvegarder la séance sur le PC", key="save_session"):
            import json, os, time as _t
            d = os.path.join(os.path.dirname(__file__), "sessions")
            os.makedirs(d, exist_ok=True)
            stamp = _t.strftime("%Y%m%d_%H%M%S")
            with open(os.path.join(d, f"seance_{stamp}.json"), "w", encoding="utf-8") as f:
                json.dump(ss.tracker.history_copy(), f, ensure_ascii=False, indent=2)
            with open(os.path.join(d, f"seance_{stamp}.csv"), "wb") as f:
                f.write(csv_bytes)
            st.success(f"Séance sauvegardée dans sessions/seance_{stamp}.*")


# ------------------------------------------------------------------ onglet « Voix de l'équipe »
@st.fragment(run_every=0.5)
def recording_panel():
    rec = ss.get("rec")
    if rec is None:
        st.caption("Choisissez une personne puis « Enregistrer », ou lancez le test rapide.")
        return
    st.markdown(recording_html(rec.snapshot()), unsafe_allow_html=True)

@st.fragment(run_every=1)
def idtest_panel():
    """Test d'identification à quatre : essais de 4 s, matrice de confusion, seuil conseillé."""
    import pandas as pd
    import test_identification as ti

    listening = "stop" in ss and not ss.stop.is_set()
    rec = ss.get("rec")
    busy = rec is not None and not rec.done
    it = ss.get("idtest")
    if it and rec is not None and rec.done and getattr(rec, "for_idtest", False) and not getattr(rec, "used", False):
        rec.used = True                                       # un essai terminé est compté une seule fois
        if rec.result and not rec.error and it["i"] < len(it["steps"]):
            step = it["steps"][it["i"]]
            it["trials"].append({"true": step["true"], "scores": rec.result["scores"],
                                 "forced": ti.UNKNOWN if rec.result["noise"] else None})
            it["thr0"], it["engine"] = rec.result["threshold"], rec.result.get("engine", "gmm")
            it["last"] = f"{step['true']} → reconnu : {rec.result['who']}"
            it["i"] += 1

    if it is None:
        names = list(C.SPEAKERS)
        missing = [n for n in names if not voices.profile_info(n)["exists"]]
        present = st.multiselect("Qui est présent ?", names, default=[n for n in names if n not in missing])
        n = st.number_input("Essais par personne", 1, 10, 3)
        extras = st.checkbox("Ajouter une voix inconnue et un bruit (utile pour régler le seuil)", True)
        no_profile = [p for p in present if p in missing]
        if missing:
            st.warning("Pas encore de voix enregistrée pour : " + ", ".join(missing)
                       + ". Enregistrez-les ci-dessus pour les inclure dans le test.")
        if st.button("▶ Démarrer le test", disabled=listening or busy or not present or bool(no_profile)):
            steps = [{"true": p, "txt": f"{p} parle", "k": i} for p in present for i in range(int(n))]
            if extras:
                steps += [{"true": ti.UNKNOWN, "txt": "Une voix NON enregistrée parle (vidéo, podcast ou personne extérieure)"}] * 2
                steps += [{"true": ti.UNKNOWN, "txt": "BRUIT : claquez dans les mains ou tapez sur la table (personne ne parle)"}]
            ss.idtest = {"steps": steps, "trials": [], "i": 0, "thr0": None, "engine": "gmm", "last": ""}
            st.rerun(scope="fragment")
        return

    steps, i = it["steps"], it["i"]
    if i < len(steps):
        step = steps[i]
        st.progress(i / len(steps), text=f"Essai {i + 1} sur {len(steps)}")
        st.markdown(f"**{step['txt']}**")
        if step["true"] != ti.UNKNOWN:
            st.caption(f"Suggestion : « {ti.PHRASES[(i * 3) % len(ti.PHRASES)]} »")
        if it["last"]:
            st.caption(f"Essai précédent : {it['last']}")
        a, b, c = st.columns(3)
        if a.button("🎤 Lancer l'essai (4 s)", key=f"idtrial_{i}", disabled=listening or busy, use_container_width=True):
            r = voices.start_quick_test(4)
            r.for_idtest = True
            ss.rec = r
            st.rerun(scope="fragment")
        if b.button("⏭ Passer", key=f"idskip_{i}", disabled=busy, use_container_width=True):
            it["i"] += 1
            st.rerun(scope="fragment")
        if c.button("✖ Annuler le test", key="idcancel", disabled=busy, use_container_width=True):
            ss.idtest = None
            st.rerun(scope="fragment")
        return

    trials, thr0 = it["trials"], it["thr0"]
    st.success("Test terminé.")
    if not trials or thr0 is None:
        st.info("Aucun essai enregistré.")
    else:
        names = list(C.SPEAKERS)
        labels = names + [ti.UNKNOWN]
        m = ti.confusion(trials, names, thr0)
        rows = [t for t in labels if sum(m[t].values())]
        st.markdown(f"**Matrice de confusion** (seuil actuel : {thr0})")
        st.dataframe(pd.DataFrame([[m[t][p] for p in labels] for t in rows], index=rows, columns=labels))
        acc, rank = ti.accuracy_by_label(trials, thr0), ti.ranking_accuracy(trials)
        st.dataframe(pd.DataFrame(
            [{"Vrai": t, "Reconnue": f"{ok}/{tot}", "Bon profil le plus proche": f"{rank[t][0]}/{rank[t][1]}" if t in rank else "–"}
             for t, (ok, tot) in acc.items()]).set_index("Vrai"))
        good = sum(ok for ok, _ in acc.values())
        st.metric("Réussite totale", f"{good}/{sum(tot for _, tot in acc.values())}")
        gap = ti.margins(trials, thr0)
        if gap is not None:
            st.caption(f"Écart moyen entre le meilleur et le deuxième profil : {gap:.2f} (confortable au-dessus de 0,10).")
        best = ti.best_threshold(trials)
        if best:
            thr, frr, far = best
            st.info(f"Seuil conseillé : **{thr:.2f}** (bonnes voix refusées : {frr:.0%}, mauvaises acceptées : {far:.0%}).")
            if st.button(f"✅ Appliquer le seuil {thr:.2f}", key="idapply"):
                key, val = voices.apply_threshold(it["engine"], thr)
                st.success(f"{key} = {val} : appliqué et enregistré dans profiles/threshold.json. "
                           "Pour les autres PC, copiez ce fichier dans profils_equipe/.")
        csv = "vrai;" + ";".join(names) + ";reconnu\n" + "\n".join(
            ";".join([t["true"]] + [f"{t['scores'].get(n, 0):.3f}" for n in names] + [ti.decision(t, thr0)]) for t in trials)
        st.download_button("⬇️ Télécharger les résultats (CSV)", data=csv.encode("utf-8-sig"),
                           file_name="resultats_identification.csv", mime="text/csv")
    if st.button("🔄 Refaire un test", key="idreset"):
        ss.idtest = None
        st.rerun(scope="fragment")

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
    with st.expander("🧪 Test d'identification à quatre (matrice de confusion et réglage du seuil)", expanded=False):
        st.caption("À faire ensemble, sur le PC de la démonstration : chacune parle à son tour pendant 4 s. "
                   "L'interface mesure les confusions et propose le meilleur seuil.")
        idtest_panel()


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
    _md = insights.to_markdown(insights.analyze(hist), C.APP_NAME)
    st.download_button("⬇️ Télécharger le résumé (.pdf)", data=insights.to_pdf(_md),
                       file_name="resume_seance.pdf", mime="application/pdf")
    st.markdown("---")
    with st.expander("📚 Tableau de bord enseignant — séances sauvegardées", expanded=False):
        import glob, json, os
        files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "sessions", "seance_*.json")), reverse=True)
        if not files:
            st.caption("Aucune séance sauvegardée pour l'instant.")
        else:
            rows = []
            for f in files[:20]:
                try:
                    data = json.load(open(f, encoding="utf-8"))
                    rows.append({"fichier": os.path.basename(f), "phrases": len(data),
                                 "personnes": len({h["personne"] for h in data})})
                except Exception:
                    pass
            if rows:
                import pandas as pd
                st.dataframe(pd.DataFrame(rows))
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
