"""Gestion des voix depuis l'interface : personnes, profils, enregistrement au micro du PC.

L'enregistrement passe par le même micro et la même chaîne (sounddevice) que l'écoute en direct :
un profil enregistré ici a donc le même « canal » que la voix analysée pendant la démo."""
import json
import os
import re
import threading
import time

import numpy as np

from . import config as C
from . import dsp
from . import speakers as sp
from . import speakers_gmm as sg
from .levels import to_db

NAME_RE = re.compile(r"^[\w\- ]{1,20}$", re.UNICODE)

SCRIPT = [
    ("Français", "Bonjour, aujourd'hui je vous présente notre projet de détection de bruit. Le système écoute le "
                 "micro, mesure le niveau sonore et reconnaît qui est en train de parler."),
    ("Darija", "واخا، دابا غادي نشرح ليكم المشروع ديالنا. السيستيم كيسمع الصوت، كيقيس الضجيج، وكيعرف شكون هو لي كيهضر."),
    ("Arabe", "نحن نعمل على مشروع لقياس مستوى الضجيج وتحديد المتحدث داخل المجموعة."),
    ("Libre", "Racontez ce que vous avez fait aujourd'hui, avec vos propres mots, un peu plus doucement puis un peu plus fort."),
]


# ------------------------------------------------------------------ personnes
def _roster_path():
    return os.path.join(sg.PROFILE_DIR, "roster.json")


def save_roster(names):
    os.makedirs(sg.PROFILE_DIR, exist_ok=True)
    with open(_roster_path(), "w", encoding="utf-8") as f:
        json.dump(list(names), f, ensure_ascii=False)
    C.SPEAKERS[:] = list(names)                 # les autres modules lisent C.SPEAKERS à chaque usage


def valid_name(name):
    name = (name or "").strip()
    return name if NAME_RE.match(name) and name.lower() != "inconnu" else None


def add_person(name):
    n = valid_name(name)
    if not n:
        raise ValueError("Nom invalide : 1 à 20 caractères (lettres, chiffres, espace ou tiret).")
    if n in C.SPEAKERS:
        raise ValueError(f"« {n} » existe déjà.")
    save_roster(list(C.SPEAKERS) + [n])
    return n


def delete_profile(name):
    for d, ext in ((sg.PROFILE_DIR, ".gmm.npz"), (sp.PROFILE_DIR, ".npy")):
        p = os.path.join(d, f"{name}{ext}")
        if os.path.exists(p):
            os.remove(p)


def remove_person(name):
    delete_profile(name)
    save_roster([n for n in C.SPEAKERS if n != name])


def quality(frames):
    """Jugement sur la quantité de voix utilisée pour le profil (≈ 70 images par seconde enregistrée)."""
    if frames is None:
        return "Enregistrée"
    if frames >= 1200:
        return "Excellente"
    if frames >= 600:
        return "Bonne"
    return "Courte : refaites avec plus de parole"


def profile_info(name):
    """{'exists', 'engine', 'when', 'frames', 'quality'} d'après les fichiers de profil."""
    g = os.path.join(sg.PROFILE_DIR, f"{name}.gmm.npz")
    r = os.path.join(sp.PROFILE_DIR, f"{name}.npy")
    if os.path.exists(g):
        frames = None
        try:
            z = np.load(g)
            frames = int(z["frames"]) if "frames" in z.files else None
        except Exception:
            pass
        return {"exists": True, "engine": "gmm", "when": os.path.getmtime(g),
                "frames": frames, "quality": quality(frames)}
    if os.path.exists(r):
        return {"exists": True, "engine": "resemblyzer", "when": os.path.getmtime(r),
                "frames": None, "quality": quality(None)}
    return {"exists": False, "engine": None, "when": None, "frames": None, "quality": ""}


# ------------------------------------------------------------------ traitements après enregistrement
def enroll_audio(name, audio, make=None):
    """Crée le profil de `name` à partir de l'audio. Retourne un résumé pour l'interface."""
    if make is None:
        from .speakers import make_speaker_id as make
    db = to_db(audio)
    warnings = []
    if db < C.SILENCE_DB:
        warnings.append("Voix très faible ou silence : rapprochez-vous du micro et parlez plus fort.")
    spk = make()
    info = spk.enroll(name, audio) or {}
    frames = info.get("images")
    q = quality(frames)
    if frames is not None and frames < 600:
        warnings.append("Peu de voix détectée : parlez en continu, sans longues pauses.")
    # SNR approximatif : écart entre le niveau global et le plancher de bruit
    try:
        import numpy as np
        w = np.asarray(audio, dtype=np.float32)
        rms = float(np.sqrt(np.mean(w ** 2))) if w.size else 0.0
        floor = float(np.percentile(np.abs(w), 10)) if w.size else 0.0
        if floor > 0 and rms / max(floor, 1e-9) < 3.0:
            warnings.append("Bruit de fond élevé : enregistrez dans un endroit plus calme.")
    except Exception:
        pass
    # similarité avec les autres profils déjà enregistrés
    try:
        scores = spk.scores(audio)
        others = {n: s for n, s in scores.items() if n != name}
        if others:
            best_other = max(others, key=others.get)
            if others[best_other] >= 0.85:
                warnings.append(f"Voix très proche de « {best_other} » : vérifiez l'enrôlement.")
    except Exception:
        pass
    return {"name": name, "db": db, "frames": frames, "quality": q, "engine": spk.name, "warnings": warnings}

def threshold_path():
    return os.path.join(os.path.dirname(__file__), "..", "profiles", "threshold.json")


def calibration_path():
    return os.path.join(os.path.dirname(__file__), "..", "profiles", "calibration.json")


def apply_calibration(calib_offset, silence_db):
    """Enregistre l'étalonnage (profiles/calibration.json) et l'applique tout de suite."""
    path = calibration_path()
    data = {"CALIB_OFFSET_DB": round(float(calib_offset), 2),
            "SILENCE_DB": round(float(silence_db), 2)}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    C.CALIB_OFFSET_DB = data["CALIB_OFFSET_DB"]
    C.SILENCE_DB = data["SILENCE_DB"]
    return data


def apply_threshold(engine, value):
    """Enregistre le seuil d'identification (profiles/threshold.json) et l'applique tout de suite."""
    key = "GMM_ACCEPT_OFFSET" if engine == "gmm" else "SIM_THRESHOLD"
    path = threshold_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    data[key] = round(float(value), 3)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    setattr(C, key, data[key])
    return key, data[key]

def quick_identify(audio, make=None):
    """Test rapide : scores de l'audio contre chaque profil et décision finale."""
    if make is None:
        from .speakers import make_speaker_id as make
    spk = make()
    if not spk.profiles:
        raise RuntimeError("Aucun profil enregistré : enregistrez d'abord au moins une voix.")
    scores = spk.scores(audio)
    noise = dsp.decide(dsp.analyze(audio)) == "bruit"
    best = max(scores, key=scores.get)
    who = "Inconnu" if noise or scores[best] < spk.default_threshold else best
    return {"scores": scores, "who": who, "noise": noise, "threshold": spk.default_threshold,
            "db": to_db(audio), "engine": spk.name}


# ------------------------------------------------------------------ enregistrement
def _mic_blocks(stop_event):
    """Générateur de blocs audio du micro du PC (float32, 16 kHz) jusqu'à stop_event."""
    import queue
    import sounddevice as sd
    q = queue.Queue()
    with sd.InputStream(samplerate=C.SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=C.BLOCK, callback=lambda indata, f, t, s: q.put(indata[:, 0].copy())):
        while not stop_event.is_set():
            try:
                yield q.get(timeout=0.5)
            except queue.Empty:
                continue


class Recorder:
    """Enregistre `seconds` secondes puis applique `work(audio)` (création de profil ou test)."""

    def __init__(self, kind, name, seconds, work, source=None):
        self.kind, self.name, self.seconds, self.work = kind, name, float(seconds), work
        self.source = source or _mic_blocks
        self.stop_event = threading.Event()
        self.got = 0
        self.level_db = 0.0
        self.t0 = None
        self.done = False
        self.error = None
        self.result = None

    def start(self):
        self.t0 = time.time()
        threading.Thread(target=self._run, daemon=True).start()
        return self

    def cancel(self):
        self.stop_event.set()

    def _run(self):
        total = int(self.seconds * C.SAMPLE_RATE)
        blocks, src = [], None
        try:
            src = self.source(self.stop_event)
            for block in src:
                blocks.append(block)
                self.got += len(block)
                self.level_db = to_db(block)
                if self.got >= total or self.stop_event.is_set():
                    break
            audio = np.concatenate(blocks)[:total] if blocks else np.zeros(0, dtype=np.float32)
            if self.stop_event.is_set() and self.got < total:
                self.error = "Enregistrement annulé."
            elif len(audio) < total * 0.9:
                self.error = "Le micro n'a pas fourni assez de son. Vérifiez le micro et réessayez."
            else:
                self.result = self.work(audio)
        except Exception as e:                       # micro absent, profil impossible, etc.
            self.error = f"{type(e).__name__} : {e}"
        finally:
            if src is not None and hasattr(src, "close"):
                src.close()
            self.done = True

    def snapshot(self):
        total = max(1, int(self.seconds * C.SAMPLE_RATE))
        progress = min(1.0, self.got / total)
        return {"kind": self.kind, "name": self.name, "progress": progress,
                "remaining": max(0.0, self.seconds * (1 - progress)), "level_db": self.level_db,
                "done": self.done, "error": self.error, "result": self.result}


def start_enrollment(name, seconds=25):
    return Recorder("enroll", name, seconds, lambda audio: enroll_audio(name, audio)).start()


def start_quick_test(seconds=4):
    return Recorder("test", "", seconds, quick_identify).start()
