"""Test guidé : le script vous dit quoi dire / faire, enregistre 3 s, puis
transcrit, classe et note si le résultat est celui attendu.
Lancer : python test_batch.py
À la fin, il affiche un résumé et écrit resultats_asr.csv (ouvrable dans Excel)."""
import csv
from collections import defaultdict

INFO, BRUIT = "information", "bruit"

SCENARIOS = [
    # (id, catégorie, consigne, attendu)
    ("FR1", "Français normal", "Dites : « Bonjour, aujourd'hui nous présentons notre projet d'IoT. »", INFO),
    ("FR2", "Français normal", "Dites : « Le système mesure le niveau de bruit dans la salle. »", INFO),
    ("AR1", "Arabe standard", "Dites : « السلام عليكم، اليوم سنقدم مشروعنا »", INFO),
    ("AR2", "Arabe standard", "Dites : « هذا النظام يقيس مستوى الضجيج في القاعة »", INFO),
    ("DA1", "Darija", "Dites : « كيداير؟ لاباس عليك؟ شنو كدير دابا؟ »  (kidayr ? labas 3lik ? chno kdir daba ?)", INFO),
    ("DA2", "Darija", "Dites : « غادي نمشي للمدرسة دابا »  (ghadi nmchi lel madrassa daba)", INFO),
    ("DA3", "Darija", "Dites : « هاد المشروع صعيب شوية ولكن غادي نكملوه »  (had lmachrou3 s3ib chwiya walakin ghadi nkamlouh)", INFO),
    ("DA4", "Darija", "Dites : « واش فهمتي الدرس ديال اليوم؟ »  (wach fhamti ddars dyal lyoum ?)", INFO),
    ("EN1", "Anglais", "Dites : « We start the meeting in five minutes. »", INFO),
    ("CH1", "Voix basse", "CHUCHOTEZ : « On commence la réunion dans cinq minutes. »", INFO),
    ("CH2", "Voix basse", "CHUCHOTEZ en arabe : « السلام عليكم، كيف حالكم؟ »", INFO),
    ("CH3", "Voix basse", "CHUCHOTEZ en darija : « واش نبداو دابا؟ »  (wach nbdaw daba ?)", INFO),
    ("CH4", "Voix basse", "Parlez TRÈS bas, à 1 m du micro : « Le projet est presque terminé. »", INFO),
    ("MO1", "Mot isolé", "Dites un seul mot : « Oui. »", BRUIT),
    ("MO2", "Mot isolé", "Faites : « hmm... » (comme si vous réfléchissiez)", BRUIT),
    ("MU1", "Musique", "Jouez de la musique SANS paroles (instrumentale) près du micro", BRUIT),
    ("MU2", "Musique", "Jouez une autre musique instrumentale, plus fort", BRUIT),
    ("MU3", "Musique", "Jouez une chanson AVEC paroles (cas difficile)", BRUIT),
    ("FO1", "Fond sonore", "Lancez une vidéo / conversation à volume bas, sans parler", BRUIT),
    ("FO2", "Fond sonore", "Même chose, à volume moyen", BRUIT),
    ("BR1", "Bruits", "Tapez dans vos mains 3 fois", BRUIT),
    ("BR2", "Bruits", "Tapez sur la table avec la main", BRUIT),
    ("BR3", "Bruits", "Tapez vite au clavier", BRUIT),
    ("BR4", "Bruits", "Déplacez une chaise ou faites claquer une porte", BRUIT),
    ("SI1", "Silence", "Ne faites rien (silence de la pièce)", BRUIT),
]


def summarize(rows):
    """rows : liste de dicts avec 'categorie' et 'ok'. Retourne (par_catégorie, ratés)."""
    cat = defaultdict(lambda: [0, 0])
    for r in rows:
        cat[r["categorie"]][1] += 1
        cat[r["categorie"]][0] += 1 if r["ok"] else 0
    return dict(cat), [r for r in rows if not r["ok"]]


def main():
    import sounddevice as sd
    from noise_detect import config as C
    from noise_detect.asr import ASR
    from noise_detect.classify import classify
    from noise_detect.levels import to_db

    asr = ASR()
    rows = []
    n = len(SCENARIOS)
    print("\nPrêt. Entrée = enregistrer 3 s | s = passer | q = quitter\n")
    for i, (sid, cat, consigne, attendu) in enumerate(SCENARIOS, 1):
        print(f"[{i}/{n}] {sid} – {cat}\n    {consigne}")
        rep = input("    > ").strip().lower()
        if rep == "q":
            break
        if rep == "s":
            continue
        rec = sd.rec(int(C.WINDOW_S * C.SAMPLE_RATE), samplerate=C.SAMPLE_RATE,
                     channels=1, dtype="float32")
        sd.wait()
        audio = rec[:, 0]
        db = to_db(audio)
        if db < C.SILENCE_DB:
            obtenu, t = BRUIT, None          # même règle que le vrai système : silence ignoré
            lang, nsp, lp, txt = "-", 1.0, -5.0, "(silence : fenêtre ignorée)"
        else:
            t = asr.transcribe(audio)
            obtenu, lang, nsp, lp, txt = classify(t), t.language, t.no_speech_prob, t.avg_logprob, t.text
        ok = obtenu == attendu
        print(f"    {db:.0f} dB | {lang} | no_speech={nsp:.2f} | logprob={lp:.2f} "
              f"| {obtenu.upper()} (attendu {attendu.upper()}) {'OK' if ok else '<<< ECART'}"
              f"\n    « {txt} »\n")
        rows.append({"id": sid, "categorie": cat, "attendu": attendu, "obtenu": obtenu,
                     "db": round(db, 1), "langue": lang, "no_speech": round(nsp, 2),
                     "logprob": round(lp, 2), "texte": txt, "ok": ok})

    if not rows:
        return
    with open("resultats_asr.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(rows)

    par_cat, rates = summarize(rows)
    print("=" * 60, "\nRÉSUMÉ\n" + "=" * 60)
    for c, (ok, tot) in par_cat.items():
        print(f"{c:18s} {ok}/{tot}")
    total_ok = sum(1 for r in rows if r["ok"])
    print(f"\nTOTAL : {total_ok}/{len(rows)}")
    print("\nÉCARTS :" if rates else "\nAucun écart.")
    for r in rates:
        print(f"  {r['id']} attendu={r['attendu']} obtenu={r['obtenu']} dB={r['db']} "
              f"lang={r['langue']} nsp={r['no_speech']} lp={r['logprob']} « {r['texte']} »")
    print("\nFichier écrit : resultats_asr.csv")


if __name__ == "__main__":
    main()