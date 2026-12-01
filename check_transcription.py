"""Vérifie la QUALITÉ de la transcription (Whisper) : le texte obtenu est-il le bon ?

Pour chaque phrase de référence, le script obtient un enregistrement, le fait transcrire par
le vrai moteur du projet (noise_detect.asr.ASR, mêmes réglages que pendant une séance), puis
compare le texte obtenu au texte attendu : pourcentage de mots justes, langue détectée,
temps de calcul et classement information / bruit.

Trois façons de l'utiliser (le .venv activé, à la racine du projet) :

  python check_transcription.py --auto
      macOS : la voix de synthèse du Mac (commande « say ») lit les phrases, rien à dire.
      Vérifie le moteur sans dépendre du micro ni de la personne qui parle.

  python check_transcription.py --micro
      Vous lisez les phrases à voix haute ; l'enregistrement s'arrête tout seul après la phrase
      (même découpage que pendant une vraie séance). Vérifie aussi le micro et votre voix.

  python check_transcription.py --wav enregistrement.wav --ref "le texte prononcé"
      Transcrit un fichier WAV existant.

Résultats affichés à l'écran et écrits dans resultats_transcription.csv.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata

# (identifiant, langue, phrase de référence)
PHRASES = [
    ("FR1", "fr", "Bonjour, aujourd'hui nous présentons notre projet d'IoT."),
    ("FR2", "fr", "Le système mesure le niveau de bruit dans la salle de classe."),
    ("FR3", "fr", "Le relais permet de commander une lampe avec l'ESP32."),
    ("FR4", "fr", "La fréquence d'échantillonnage doit respecter la condition de Shannon."),
    ("FR5", "fr", "Pourquoi le transistor est-il placé avant le relais ?"),
    ("EN1", "en", "We start the meeting in five minutes."),
    ("AR1", "ar", "السلام عليكم، اليوم سنقدم مشروعنا"),
    ("AR2", "ar", "هذا النظام يقيس مستوى الضجيج في القاعة"),
]

GOOD, OK = 85.0, 70.0          # seuils d'appréciation du % de mots justes


# --- Comparaison de textes -----------------------------------------------------------

_AR_DIACRITICS = re.compile("[ً-ْٰـ]")     # voyelles courtes, tatweel


def normalize(text: str) -> list[str]:
    """Mots comparables : minuscules, sans ponctuation ; en arabe, sans voyelles courtes et
    avec les variantes de alef / ya / ta marbuta unifiées (Whisper les écrit au choix)."""
    t = unicodedata.normalize("NFC", text.lower())
    t = _AR_DIACRITICS.sub("", t)
    t = t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "’": "'"}))
    t = re.sub(r"[^\w']+", " ", t)                     # ponctuation -> espace
    t = t.replace("'", " ")                            # « d'IoT » -> « d iot »
    t = re.sub(r"(?<=[a-z])\s+(?=\d)", "", t)          # « ESP 32 » / « ESP-32 » -> « esp32 »
    return t.split()


def word_errors(ref: list[str], hyp: list[str]) -> int:
    """Distance d'édition en mots (substitutions + oublis + ajouts)."""
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def word_accuracy(reference: str, transcript: str) -> float:
    """% de mots justes = 100 × (1 − taux d'erreur sur les mots), borné à 0."""
    ref, hyp = normalize(reference), normalize(transcript)
    if not ref:
        return 100.0 if not hyp else 0.0
    return max(0.0, 100.0 * (1 - word_errors(ref, hyp) / len(ref)))


def verdict(acc: float) -> str:
    return "bon" if acc >= GOOD else "moyen" if acc >= OK else "mauvais"


# --- Obtenir l'audio -----------------------------------------------------------------

def mac_voices() -> dict[str, str]:
    """Une voix de synthèse installée par langue (« say -v ? »), ex. {'fr': 'Thomas'}."""
    try:
        out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    preferred = {"fr": ["Thomas", "Amélie", "Audrey"], "en": ["Samantha", "Alex", "Daniel"],
                 "ar": ["Majed", "Maged", "Tarik"]}
    found: dict[str, list[str]] = {}
    for line in out.splitlines():
        m = re.match(r"^(.+?)\s{2,}([a-z]{2})[_-]\w+", line)
        if m:
            found.setdefault(m.group(2), []).append(m.group(1).strip())
    voices = {}
    for lang, names in found.items():
        best = [n for n in preferred.get(lang, []) if n in names]
        voices[lang] = best[0] if best else names[0]
    return voices


def synthesize(text: str, voice: str, sr: int):
    """Fait lire `text` par la voix du Mac et retourne l'audio (float32 mono, sr Hz)."""
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "phrase.wav")
        subprocess.run(["say", "-v", voice, "-o", path, "--file-format=WAVE",
                        f"--data-format=LEI16@{sr}", text], check=True, timeout=60)
        audio, file_sr = sf.read(path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if file_sr != sr:
        from backend.services.audio_utils import resample
        audio = resample(audio, file_sr, sr)
    return audio


def record_phrase(max_s: float = 12.0):
    """Enregistre au micro jusqu'à la fin de la phrase, avec le découpage d'une vraie séance."""
    import numpy as np
    import sounddevice as sd
    from noise_detect import config as C
    from noise_detect.segmenter import Segmenter

    seg = Segmenter()
    blocks, done = [], None
    with sd.InputStream(samplerate=C.SAMPLE_RATE, channels=1, dtype="float32", blocksize=C.BLOCK) as stream:
        t_end = time.time() + max_s
        while time.time() < t_end and done is None:
            block, _ = stream.read(C.BLOCK)
            block = block[:, 0].copy()
            blocks.append(block)
            done, _ = seg.push(block)
    if done is not None:
        return done
    return np.concatenate(blocks) if blocks else np.zeros(0, dtype="float32")


def load_wav(path: str, sr: int):
    from backend.services.audio_utils import wav_to_float32
    with open(path, "rb") as f:
        return wav_to_float32(f.read(), sr)


# --- Programme -----------------------------------------------------------------------

def check(asr, ref_id: str, lang: str, reference: str, audio, sr: int) -> dict:
    from noise_detect.classify import classify
    from noise_detect.levels import to_db

    t0 = time.time()
    tr = asr.transcribe(audio)
    dt = time.time() - t0
    acc = word_accuracy(reference, tr.text)
    return {"id": ref_id, "langue_attendue": lang, "langue_detectee": tr.language,
            "mots_justes_pct": round(acc, 1), "verdict": verdict(acc),
            "classement": classify(tr), "db": round(to_db(audio), 1),
            "duree_audio_s": round(len(audio) / sr, 2), "temps_calcul_s": round(dt, 2),
            "passes": getattr(asr, "last_passes", 1), "reference": reference, "transcription": tr.text}


def print_row(r: dict):
    flag = {"bon": "OK ", "moyen": "~  ", "mauvais": "!! "}[r["verdict"]]
    lang_ok = "" if r["langue_detectee"] == r["langue_attendue"] else f" (attendu {r['langue_attendue']})"
    print(f"  {flag}{r['id']:<4} {r['mots_justes_pct']:5.1f} % de mots justes · langue {r['langue_detectee']}{lang_ok}"
          f" · {r['classement']} · {r['temps_calcul_s']:.1f} s de calcul pour {r['duree_audio_s']:.1f} s d'audio")
    print(f"       attendu : {r['reference']}")
    print(f"       obtenu  : {r['transcription'] or '(rien)'}")


def summary(rows: list[dict]) -> str:
    if not rows:
        return "Aucune phrase testée."
    n = len(rows)
    acc = sum(r["mots_justes_pct"] for r in rows) / n
    lang_ok = sum(r["langue_detectee"] == r["langue_attendue"] for r in rows)
    info = sum(r["classement"] == "information" for r in rows)
    speed = sum(r["temps_calcul_s"] for r in rows) / max(sum(r["duree_audio_s"] for r in rows), 1e-9)
    by_lang: dict[str, list[float]] = {}
    for r in rows:
        by_lang.setdefault(r["langue_attendue"], []).append(r["mots_justes_pct"])
    lines = [
        f"Phrases testées           : {n}",
        f"Mots justes (moyenne)     : {acc:.1f} %  -> {verdict(acc).upper()}",
        "  par langue              : " + ", ".join(f"{k} {sum(v) / len(v):.0f} %" for k, v in by_lang.items()),
        f"Langue bien détectée      : {lang_ok}/{n}",
        f"Classées « information »  : {info}/{n} (toutes devraient l'être : ce sont de vraies phrases)",
        f"Vitesse                   : {speed:.2f} s de calcul par seconde d'audio "
        f"({'temps réel OK' if speed < 1 else 'plus lent que le temps réel'})",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Vérifie la qualité de la transcription Whisper.")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--auto", action="store_true", help="voix de synthèse du Mac (macOS seulement)")
    g.add_argument("--micro", action="store_true", help="vous lisez les phrases au micro")
    g.add_argument("--wav", help="fichier WAV à transcrire")
    p.add_argument("--ref", default="", help="texte prononcé dans le fichier (avec --wav)")
    p.add_argument("--langue", default="fr", help="langue attendue du fichier (avec --wav)")
    p.add_argument("--csv", default="resultats_transcription.csv")
    args = p.parse_args(argv)

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from noise_detect import config as C
    from noise_detect.asr import ASR

    sr = C.SAMPLE_RATE
    if args.auto and not shutil.which("say"):
        print("--auto demande macOS (commande « say »). Utilisez --micro ou --wav.")
        return 2
    voices = mac_voices() if args.auto else {}

    print(f"Chargement de Whisper « {C.WHISPER_MODEL} » (1re fois : téléchargement)...")
    t0 = time.time()
    asr = ASR()
    print(f"Whisper {asr.model_name} prêt en {time.time() - t0:.1f} s. "
          f"Filtre de silence Whisper : {'activé' if C.WHISPER_VAD else 'désactivé'}.\n")

    rows = []
    if args.wav:
        audio = load_wav(args.wav, sr)
        r = check(asr, "WAV", args.langue, args.ref, audio, sr)
        if not args.ref:
            print(f"Transcription : {r['transcription']}\n(donnez --ref \"...\" pour mesurer les mots justes)")
            return 0
        rows.append(r)
        print_row(r)
    else:
        for ref_id, lang, text in PHRASES:
            if args.auto:
                if lang not in voices:
                    print(f"  --  {ref_id}  pas de voix « {lang} » installée sur ce Mac : phrase ignorée "
                          f"(Réglages Système > Accessibilité > Contenu énoncé > Voix pour en ajouter).")
                    continue
                audio = synthesize(text, voices[lang], sr)
            else:
                ans = input(f"\n[{ref_id}] Lisez : « {text} »\n  Entrée = enregistrer, s = passer, q = quitter > ")
                if ans.strip().lower() == "q":
                    break
                if ans.strip().lower() == "s":
                    continue
                print("  Parlez... (arrêt automatique après la phrase)")
                audio = record_phrase()
                if len(audio) < 0.3 * sr:
                    print("  Rien de détecté : rapprochez-vous du micro (et vérifiez l'autorisation Micro).")
                    continue
            r = check(asr, ref_id, lang, text, audio, sr)
            rows.append(r)
            print_row(r)

    if rows:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print("\n=== Résumé ===\n" + summary(rows))
    if rows:
        print(f"\nDétail : {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
