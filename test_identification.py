"""Test d'identification des voix, à faire à quatre sur le PC de la démo.

Prérequis : les profils de tout le monde sont enregistrés
    python -m noise_detect.enroll Prénom
Lancer : python test_identification.py            (5 essais de 4 s par personne)
         python test_identification.py --n 8 --duree 3
         python test_identification.py --qui Rajae  (si une seule personne est présente)
Résultat : matrice de confusion, taux de réussite, seuil conseillé,
et resultats_identification.csv."""
import argparse
import csv

from noise_detect import config as C

PHRASES = [
    "Aujourd'hui nous testons notre projet de détection de bruit.",
    "Le professeur nous a demandé de présenter une démonstration.",
    "كيداير؟ لاباس عليك؟ شنو كدير دابا؟",
    "Je parle normalement, à ma distance habituelle du micro.",
    "غادي نكملو هاد المشروع قبل نهار واحد وعشرين",
    "Hier, j'ai travaillé sur le tableau de bord toute la soirée.",
    "On répète encore une fois pour être sûr du résultat.",
    "هذا مشروع جميل ونتمنى أن ينجح في العرض",
]
UNKNOWN = "Inconnu"


# ------------------------------------------------------------ analyse (testable)
def predict(scores, thr):
    best = max(scores, key=scores.get)
    return best if scores[best] >= thr else UNKNOWN


def decision(trial, thr):
    """Comme le pipeline : un son jugé « bruit » par l'analyse acoustique n'est pas identifié."""
    return trial.get("forced") or predict(trial["scores"], thr)


def confusion(trials, names, thr):
    labels = list(names) + [UNKNOWN]
    m = {t: {p: 0 for p in labels} for t in labels}
    for tr in trials:
        m[tr["true"]][decision(tr, thr)] += 1
    return m


def accuracy_by_label(trials, thr):
    out = {}
    for tr in trials:
        ok, tot = out.get(tr["true"], (0, 0))
        out[tr["true"]] = (ok + (decision(tr, thr) == tr["true"]), tot + 1)
    return out

def ranking_accuracy(trials):
    """Par personne : combien de fois le bon profil est le plus proche, quel que soit le seuil.
    Sépare la qualité des profils (classement) du réglage du seuil (acceptation)."""
    out = {}
    for t in trials:
        if t["true"] == UNKNOWN or t.get("forced"):
            continue
        ok, tot = out.get(t["true"], (0, 0))
        vals = list(t["scores"].values())
        best = max(t["scores"], key=t["scores"].get)
        hit = best == t["true"] and len(set(vals)) > 1
        out[t["true"]] = (ok + hit, tot + 1)
    return out

def best_threshold(trials):
    """Seuil qui sépare le mieux : scores du bon profil (cibles) contre scores des autres
    profils et des voix inconnues (imposteurs). Retourne (seuil, refus_à_tort, accepté_à_tort)."""
    trials = [t for t in trials if not t.get("forced")]          # les bruits n'arrivent jamais à l'identification
    target = [t["scores"][t["true"]] for t in trials if t["true"] in t["scores"]]
    impostor = [s for t in trials for n, s in t["scores"].items() if n != t["true"]]
    vals = sorted(set(target + impostor))
    if not target or not impostor:
        return None
    points = [vals[0] - 0.01] + [(a + b) / 2 for a, b in zip(vals, vals[1:])] + [vals[-1] + 0.01]
    good = [sum(x >= p for x in target) + sum(y < p for y in impostor) for p in points]
    top = [p for p, g in zip(points, good) if g == max(good)]
    thr = top[len(top) // 2]                              # milieu du plateau
    frr = sum(x < thr for x in target) / len(target)
    far = sum(y >= thr for y in impostor) / len(impostor)
    return thr, frr, far


def margins(trials, thr):
    """Écart moyen entre le meilleur score et le deuxième, sur les essais réussis."""
    gaps = []
    for t in trials:
        if t["true"] != UNKNOWN and decision(t, thr) == t["true"]:
            s = sorted(t["scores"].values(), reverse=True)
            if len(s) > 1:
                gaps.append(s[0] - s[1])
    return sum(gaps) / len(gaps) if gaps else None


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