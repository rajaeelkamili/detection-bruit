"""Plateforme SoundScope. Lancer : streamlit run app.py"""
import os
import threading
import time
import streamlit as st

from noise_detect import config as C
from noise_detect import evaluation as ev
from noise_detect import insights, llm, voices
from noise_detect.pipeline import run_demo, run_demo_audio, run_mic
from noise_detect.stats import Tracker
from noise_detect.ui import (CSS, LIGHT_CSS, board_html, evaluation_html, insights_html, log_table,
                             next_prev, recording_html, voice_card_html)

st.set_page_config(page_title=C.APP_NAME, page_icon="🎙️", layout="wide")
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

ss = st.session_state
EVAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evaluations")
if ss.get("light"):
    st.markdown(f"<style>{LIGHT_CSS}</style>", unsafe_allow_html=True)
PRESENTATION = bool(ss.get("big", False))
if PRESENTATION:
    # Plein écran : on masque menu, barre du haut et onglets
    st.markdown("<style>[data-testid='stSidebar'], [data-testid='stHeader'], "
                "[data-testid='stToolbar'], [data-testid='collapsedControl'], "
                "[data-testid='stSidebarCollapsedControl'] {display:none !important;} "
                "[data-testid='stExpander'] {display:none !important;} "
                ".block-container {padding-top:0.6rem !important; max-width:100% !important;}"
                "[data-testid='stMainBlockContainer'] {padding-bottom:1rem !important;}"
                ".empty-state {max-width:760px !important; padding:80px 40px !important;}</style>",
                unsafe_allow_html=True)
    _spacer, _exit = st.columns([6, 2])
    with _exit:
        st.button("✖ Quitter", use_container_width=True,
                  on_click=lambda: ss.__setitem__("big", False),
                  help="Quitter le mode présentation")


# ------------------------------------------------------------------ menu de gauche
st.sidebar.markdown(f"## 🎙️ {C.APP_NAME}")
mode = "Micro"
st.sidebar.toggle("Mode présentation (plein écran)", key="big")
st.sidebar.toggle("☀️ Mode clair", key="light")
st.sidebar.checkbox("✅ Accord des personnes pour analyser leur voix", value=True, key="consent")
c1, c2 = st.sidebar.columns(2)
if c1.button("▶ Démarrer", use_container_width=True, disabled=not ss.get("consent", True)):
    if "stop" in ss:
        ss.stop.set()
    ss.tracker, ss.stop = Tracker(C.SPEAKERS), threading.Event()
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


# ------------------------------------------------------------------ onglet « Évaluation »
def _eval_protocol_md():
    lines = ["| Code | Condition | Consigne | Durée |", "|---|---|---|---|"]
    for c in ev.CONDITIONS:
        lines.append(f"| {c.code} | {c.label} | {c.hint} | {c.seconds:.0f} s |")
    return "\n".join(lines)


def _eval_consume(stt, rec):
    """Ajoute un essai dès qu'un enregistrement lancé par l'évaluation est terminé."""
    if rec is None or not rec.done or not getattr(rec, "for_eval", False) or getattr(rec, "used", False):
        return False
    rec.used = True
    if rec.error:
        stt["last"] = f"Erreur : {rec.error}"
        return True
    if not rec.result or stt["i"] >= len(stt["steps"]):
        return True
    step = stt["steps"][stt["i"]]
    r = rec.result
    stt["trials"].append({
        "true": step["true"], "scores": r.get("scores") or {},
        "forced": ev.UNKNOWN if r.get("noise") else None,
        "condition": step["condition"], "duree": step["duree"],
        "langue": step.get("langue", ""), "distance": step.get("distance", 0.5),
        "db": r.get("db"), "human": step.get("human", ""), "when": time.time(),
    })
    stt["thr0"] = r.get("threshold")
    stt["engine"] = r.get("engine", "")
    stt["last"] = f"{step['true']} → reconnu : {r.get('who', '?')}"
    stt["i"] += 1
    return True


def _eval_setup():
    names = list(C.SPEAKERS)
    infos = {n: voices.profile_info(n) for n in names}
    missing = [n for n in names if not infos[n]["exists"]]
    if missing:
        st.warning("Pas encore de voix enregistrée pour : " + ", ".join(missing)
                   + ". Enregistrez-les dans l'onglet « Voix de l'équipe » avant de commencer.")
    present = st.multiselect("Qui est présent ?", names,
                             default=[n for n in names if n not in missing], key="eval_present")
    codes = st.multiselect(
        "Conditions à tester", [c.code for c in ev.CONDITIONS],
        default=list(ev.DEFAULT_CODES),
        format_func=lambda code: f"{code} · {ev.CONDITION_BY_CODE[code].label}",
        key="eval_conds",
    )
    a, b, c = st.columns(3)
    per = a.number_input("Essais par personne et par condition", 1, 5, 2, key="eval_per")
    blind = b.checkbox("Mode aveugle (résultat caché jusqu'à la fin)", value=True, key="eval_blind")
    human = c.checkbox("Noter aussi le pronostic humain", value=False, key="eval_human")
    steps = ev.plan_steps(present, int(per), codes)
    secs = ev.estimate_seconds(steps)
    st.caption(f"{len(steps)} essais · {secs:.0f} s de parole · environ "
               f"{secs / 60 + len(steps) * 0.25:.0f} min avec les consignes.")
    no_profile = [p for p in present if p in missing]
    if st.button("▶ Démarrer l'évaluation", type="primary",
                 disabled=not present or bool(no_profile) or not codes):
        ss.evalrun = {
            "steps": steps, "trials": [], "i": 0, "thr0": None, "engine": "",
            "last": "", "blind": bool(blind), "human": bool(human), "started": time.time(),
            "meta": {"present": present, "codes": codes, "per_person": int(per),
                     "blind": bool(blind), "human": bool(human), "engine": ev.active_engine()},
        }
        st.rerun(scope="fragment")
    if not steps:
        st.info("Choisissez au moins une personne et une condition.")


def _eval_running(stt, names, listening, busy):
    steps, i = stt["steps"], stt["i"]
    step = steps[i]
    cond = ev.CONDITION_BY_CODE.get(step["condition"])
    st.progress(i / len(steps), text=f"Essai {i + 1} sur {len(steps)}")
    st.markdown(f"### {step['condition']} · {cond.label if cond else ''}")
    st.info(step["txt"])
    if cond:
        st.caption(cond.hint)
    if step["true"] != ev.UNKNOWN:
        st.caption(f"Suggestion : « {ev.PHRASES[i % len(ev.PHRASES)]} »")
    if stt.get("human"):
        step["human"] = st.selectbox(
            "Pronostic humain (les trois autres personnes)",
            [""] + names + [ev.UNKNOWN], index=0, key=f"eval_h_{i}",
            format_func=lambda x: x or "— pas de pronostic —",
        )
    if stt.get("last") and not stt.get("blind"):
        st.caption(f"Essai précédent : {stt['last']}")
    a, b, c = st.columns([2, 1, 1])
    if a.button(f"🎤 Lancer l'essai ({step['duree']:.0f} s)", key=f"eval_go_{i}",
                disabled=listening or busy, use_container_width=True, type="primary"):
        r = voices.start_quick_test(step["duree"])
        r.for_eval = True
        ss.rec = r
        st.rerun(scope="fragment")
    if b.button("⏭ Passer", key=f"eval_skip_{i}", disabled=busy, use_container_width=True):
        stt["i"] += 1
        st.rerun(scope="fragment")
    if c.button("✖ Annuler", key=f"eval_cancel_{i}", disabled=busy, use_container_width=True):
        ss.evalrun = None
        st.rerun(scope="fragment")


def _eval_history(names):
    with st.expander("📁 Évaluations enregistrées sur ce PC", expanded=False):
        files = ev.load_evaluations(EVAL_DIR)
        if not files:
            st.caption("Aucune évaluation enregistrée pour l'instant.")
            return
        labels = [f"{d.get('created_str', '?')} · {d.get('meta', {}).get('engine', '?')} · "
                  f"{len(d.get('trials', []))} essais" for d in files]
        idx = st.selectbox("Charger une évaluation", range(len(files)),
                           format_func=lambda i: labels[i], key="eval_load")
        data = files[idx]
        meta = data.get("meta") or {}
        thr = meta.get("threshold")
        if thr is None:
            thr = C.GMM_ACCEPT_OFFSET if meta.get("engine") == "gmm" else C.SIM_THRESHOLD
        trials = data.get("trials", [])
        st.markdown(evaluation_html(ev.summary(trials, names, thr),
                                    ev.by_condition(trials, names, thr),
                                    engine=meta.get("engine", "")), unsafe_allow_html=True)
        st.download_button("⬇️ Télécharger cette évaluation (CSV)",
                           data=ev.to_csv(trials, names, thr).encode("utf-8-sig"),
                           file_name=f"{data.get('file', 'evaluation').replace('.json', '')}.csv",
                           mime="text/csv", key="eval_dl_old")


def _eval_results(stt, names):
    import pandas as pd

    trials, thr0 = stt["trials"], stt["thr0"]
    if not trials or thr0 is None:
        st.info("Aucun essai exploitable. Relancez l'évaluation.")
    else:
        summary = ev.summary(trials, names, thr0)
        by_cond = ev.by_condition(trials, names, thr0)
        st.markdown(evaluation_html(summary, by_cond, engine=stt.get("engine", "")),
                    unsafe_allow_html=True)

        rows = []
        for code, s in by_cond.items():
            cond = ev.CONDITION_BY_CODE.get(code)
            rows.append({
                "Condition": code, "Libellé": cond.label if cond else code,
                "Réussite": f"{s['correct']}/{s['n']}",
                "Exactitude": f"{100 * (s['accuracy'] or 0):.0f} %",
                "Marge": f"{s['margin']:.2f}" if s["margin"] is not None else "–",
                "EER": f"{100 * s['eer']:.0f} %" if s["eer"] is not None else "–",
            })
        st.dataframe(pd.DataFrame(rows).set_index("Condition"))

        prows = []
        for n, d in summary["per_speaker"].items():
            rejected = (summary.get("confusion", {}).get(n, {}) or {}).get(ev.UNKNOWN, 0)
            confusions = [f"{k} ({v})" for k, v in d["confused_with"].items()]
            if rejected:
                confusions.append(f"Inconnu ({rejected})")
            prows.append({
                "Personne": n, "Réussite": f"{d['ok']}/{d['n']}",
                "Classement": f"{d['rank_ok']}/{d['rank_n']}" if d["rank_n"] else "–",
                "Confusions": ", ".join(confusions) or "—",
            })
        st.dataframe(pd.DataFrame(prows).set_index("Personne"))

        grid = []
        for code, s in by_cond.items():
            row = {"Condition": code}
            for n in names:
                d = (s.get("per_speaker") or {}).get(n, {})
                row[n] = f"{d.get('ok', 0)}/{d.get('n', 0)}" if d.get("n") else "–"
            u = s.get("unknown") or {}
            row["Inconnu"] = f"{u.get('ok', 0)}/{u.get('n', 0)}" if u.get("n") else "–"
            grid.append(row)
        st.caption("Réussite par condition et par personne (essais réussis / essais faits).")
        st.dataframe(pd.DataFrame(grid).set_index("Condition"))

        targets, impostors = ev.verification_pairs(trials, names)
        points = ev.roc_points(targets, impostors)
        if points:
            st.markdown("**Courbe FAR / FRR** — le croisement le plus bas donne l'EER.")
            st.line_chart(pd.DataFrame(points).set_index("seuil"), height=220,
                          color=["#ef5b5b", "#2ee59d"])

        best = ev.best_threshold(trials)
        if best:
            thr, frr, far = best
            engine = stt.get("engine") or ev.active_engine()
            key = "GMM_ACCEPT_OFFSET" if engine == "gmm" else "SIM_THRESHOLD"
            st.info(f"Seuil conseillé : **{thr:.2f}** ({key}) — bonnes voix refusées {frr:.0%}, "
                    f"mauvaises acceptées {far:.0%}. Appliquez-le puis refaites C1 pour vérifier.")
            if st.button(f"✅ Appliquer le seuil {thr:.2f}", key="eval_apply"):
                k, v = voices.apply_threshold(engine, thr)
                st.success(f"{k} = {v} : enregistré dans profiles/threshold.json.")

        hs = ev.human_summary(trials, thr0)
        if hs:
            st.markdown("**Machine vs humain**")
            m1, m2 = st.columns(2)
            m1.metric("Pronostic humain", f"{hs['ok']}/{hs['n']}", f"{100 * hs['accuracy']:.0f} %")
            m2.metric("Machine", f"{summary['correct']}/{summary['n']}",
                      f"{100 * (summary['accuracy'] or 0):.0f} %")
            st.dataframe(pd.DataFrame(hs["rows"]))

        st.markdown("---")
        d1, d2 = st.columns(2)
        with d1:
            if st.button("💾 Enregistrer cette évaluation", use_container_width=True):
                path = ev.save_evaluation(trials, {
                    "engine": stt.get("engine", ""), "threshold": thr0,
                    "present": stt["meta"].get("present", []),
                    "codes": stt["meta"].get("codes", []),
                    "per_person": stt["meta"].get("per_person"),
                    "blind": stt.get("blind"), "human": stt.get("human"),
                }, EVAL_DIR)
                st.success(f"Enregistrée : {os.path.basename(path)}")
        with d2:
            st.download_button("⬇️ Télécharger les essais (CSV)",
                               data=ev.to_csv(trials, names, thr0).encode("utf-8-sig"),
                               file_name="evaluation_identification.csv", mime="text/csv",
                               use_container_width=True)

    if st.button("🔄 Nouvelle évaluation", key="eval_restart"):
        ss.evalrun = None
        st.rerun(scope="fragment")


@st.fragment(run_every=1)
def evaluation_panel():
    listening = "stop" in ss and not ss.stop.is_set()
    rec = ss.get("rec")
    busy = rec is not None and not rec.done
    stt = ss.get("evalrun")
    if stt is not None:
        _eval_consume(stt, rec)
    if stt is None:
        _eval_setup()
        _eval_history(list(C.SPEAKERS))
        return
    if stt["i"] < len(stt["steps"]):
        _eval_running(stt, list(C.SPEAKERS), listening, busy)
        return
    _eval_results(stt, list(C.SPEAKERS))


def evaluation_tab():
    st.markdown("### 📊 Évaluation de l'identification")
    st.caption("Mesurez la capacité du système à reconnaître et distinguer les quatre voix, "
               "condition par condition : distance, voix basse, langues, phrases courtes, "
               "chevauchement et voix inconnues.")
    engine = ev.active_engine()
    thr = C.GMM_ACCEPT_OFFSET if engine == "gmm" else C.SIM_THRESHOLD
    st.caption(f"Moteur actif : **{engine}** · seuil actuel : **{thr:.2f}** "
               "(le moteur réellement utilisé apparaît aussi après le premier essai).")
    if engine == "gmm":
        st.info("Le moteur GMM fonctionne sans torch. Pour une meilleure séparation des voix, "
                "installez torch + resemblyzer : le repli sur GMM reste automatique si torch est bloqué.")
    with st.expander("📋 Protocole de la réunion (à lire avant de commencer)", expanded=False):
        st.markdown(_eval_protocol_md())
        st.markdown("1. Enregistrez les quatre voix le même jour, sur ce PC, à 50 cm du micro.\n"
                    "2. Lancez C1 (référence), puis C2, C5 et C8. Si le temps le permet, ajoutez C3, C4, C6 et C7.\n"
                    "3. Appliquez le seuil conseillé, puis refaites C1 pour vérifier.\n"
                    "4. Enregistrez l'évaluation : elle sert de preuve et de comparaison entre séances.\n"
                    "5. En mode aveugle, les trois autres pronostiquent avant la révélation finale.")
    evaluation_panel()


# ------------------------------------------------------------------ assemblage
if PRESENTATION:
    board()
else:
    tab_live, tab_ai, tab_eval, tab_voices = st.tabs(
        ["🎛️ Direct", "🧠 Analyse IA", "📊 Évaluation", "🎙️ Voix de l'équipe"])
    with tab_live:
        board()
    with tab_ai:
        insights_tab()
    with tab_eval:
        evaluation_tab()
    with tab_voices:
        voices_tab()
