"""Test d'identification des voix, à faire à quatre sur le PC de la démo.

Prérequis : les profils de tout le monde sont enregistrés
    python -m noise_detect.enroll Prénom
Lancer : python test_identification.py            (5 essais de 4 s par personne)
         python test_identification.py --n 8 --duree 3
         python test_identification.py --qui Rajae  (si une seule personne est présente)
Résultat : matrice de confusion, taux de réussite, seuil conseillé,
et resultats_identification.csv.

Les métriques viennent de ``noise_detect.evaluation`` : l'interface Streamlit
et ce script calculent donc exactement la même chose.
"""
import argparse
import csv

from noise_detect import config as C
from noise_detect.evaluation import (PHRASES, UNKNOWN, accuracy_by_label, best_threshold,
                                     confusion, decision, margins, predict, ranking_accuracy)


# ------------------------------------------------------------ enregistrement
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5, help="essais par personne")
    ap.add_argument("--duree", type=float, default=4.0, help="durée d'un essai (s)")
    ap.add_argument("--qui", nargs="+", help="seulement ces personnes sont présentes (ex. --qui Rajae)")
    args = ap.parse_args()

    import sounddevice as sd
    from noise_detect import dsp
    from noise_detect.speakers import make_speaker_id

    spk = make_speaker_id()
    missing = [n for n in C.SPEAKERS if n not in spk.profiles]
    if missing:
        print("Profils manquants :", ", ".join(missing),
              "\n-> python -m noise_detect.enroll <Prénom> pour chacune, puis relancez.")
        return
    names = list(C.SPEAKERS)
    present = [n for n in names if not args.qui or n in args.qui]
    plan = ([(n, f"{n} parle", args.n) for n in present]
            + [(UNKNOWN, "VOIX NON ENREGISTRÉE : vidéo/podcast, ou une personne extérieure au groupe", 4),
               (UNKNOWN, "BRUIT : claquements de mains, table, chaise (personne ne parle)", 2)])
    trials, k = [], 0
    for true, consigne, n in plan:
        print(f"\n=== {consigne} ({n} essais de {args.duree:.0f} s) ===")
        for i in range(n):
            if true != UNKNOWN:
                print(f"  Suggestion : « {PHRASES[k % len(PHRASES)]} »")
                k += 1
            action = "faites du bruit" if "BRUIT" in consigne else "parlez"
            input(f"  Essai {i + 1}/{n} : Entrée, puis {action}... ")
            rec = sd.rec(int(args.duree * C.SAMPLE_RATE), samplerate=C.SAMPLE_RATE,
                         channels=1, dtype="float32")
            sd.wait()
            sc = spk.scores(rec[:, 0])
            noise = dsp.decide(dsp.analyze(rec[:, 0])) == "bruit"
            trial = {"true": true, "scores": sc, "forced": UNKNOWN if noise else None}
            pred = decision(trial, spk.default_threshold)
            txt = "  ".join(f"{a}={b:.2f}" for a, b in sc.items())
            print(f"    -> reconnu : {pred:10s} {'OK' if pred == true else '<<< ECART'}   [{txt}]")
            if noise:
                print("    (son jugé « bruit » par l'analyse acoustique : il n'est pas identifié, comme dans le vrai système)")
            trials.append(trial)

    thr0 = spk.default_threshold
    print("\n" + "=" * 62 + f"\nMATRICE DE CONFUSION (seuil actuel {thr0})\n" + "=" * 62)
    labels = names + [UNKNOWN]
    m = confusion(trials, names, thr0)
    print(f"{'vrai \\ reconnu':16s}" + "".join(f"{p[:9]:>10s}" for p in labels))
    for t in labels:
        if sum(m[t].values()):
            print(f"{t:16s}" + "".join(f"{m[t][p]:>10d}" for p in labels))
    print()
    for t, (ok, tot) in accuracy_by_label(trials, thr0).items():
        print(f"{t:12s} {ok}/{tot}")
    print("\nCLASSEMENT (le bon profil est le plus proche, quel que soit le seuil) :")
    for t, (ok, tot) in ranking_accuracy(trials).items():
        print(f"{t:12s} {ok}/{tot}")
    allok = sum(1 for t in trials if decision(t, thr0) == t["true"])
    print(f"\nTOTAL : {allok}/{len(trials)}")
    g = margins(trials, thr0)
    if g is not None:
        print(f"Écart moyen entre le meilleur et le deuxième profil : {g:.2f} (confortable si > 0,10)")
    bt = best_threshold(trials)
    if bt:
        thr, frr, far = bt
        print(f"\nSEUIL CONSEILLÉ : {'GMM_ACCEPT_OFFSET' if C.SPEAKER_BACKEND == 'gmm' else 'SIM_THRESHOLD'} = {thr:.2f}"
              f"  (bonnes voix refusées : {frr:.0%}, mauvaises acceptées : {far:.0%})")
    with open("resultats_identification.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["vrai"] + names + ["reconnu"])
        for t in trials:
            w.writerow([t["true"]] + [round(t["scores"][n], 3) for n in names]
                       + [decision(t, thr0)])
    print("\nFichier écrit : resultats_identification.csv")


if __name__ == "__main__":
    main()
