import random
import time
from . import config as C
from .classify import classify
from .levels import to_db


def process_window(audio, tracker, spk, asr):
    """Traite une fenêtre audio. Retourne True si elle a été comptée."""
    db = to_db(audio)
    if db < C.SILENCE_DB:
        return False
    who, _ = spk.identify(audio)
    t = asr.transcribe(audio)
    tracker.add(who, db, classify(t), t.text, t.language)
    return True


def run_mic(tracker, stop_event):
    import sounddevice as sd
    from .asr import ASR
    from .speakers import SpeakerID
    spk, asr = SpeakerID(), ASR()
    n = int(C.WINDOW_S * C.SAMPLE_RATE)
    while not stop_event.is_set():
        rec = sd.rec(n, samplerate=C.SAMPLE_RATE, channels=1, dtype="float32")
        sd.wait()
        process_window(rec[:, 0], tracker, spk, asr)


def run_demo(tracker, stop_event):
    """Données simulées : permet de développer le tableau de bord sans micro."""
    texts = ["Bonjour tout le monde, on commence la réunion", "", "هذا مثال بسيط للتجربة", "hmm"]
    while not stop_event.is_set():
        who = random.choice(C.SPEAKERS)
        t = random.choice(texts)
        db = random.uniform(40, 95)
        label = "information" if len(t.split()) >= C.MIN_WORDS else "bruit"
        tracker.add(who, db, label, t, "demo")
        time.sleep(0.5)
