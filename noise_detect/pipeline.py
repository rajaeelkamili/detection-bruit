import queue
import random
import time

import numpy as np

from . import config as C
from .classify import classify
from .levels import to_db


class Windower:
    """Découpe un flux audio continu en fenêtres de n échantillons."""

    def __init__(self, n):
        self.n = n
        self.buf = np.zeros(0, dtype=np.float32)

    def push(self, chunk):
        self.buf = np.concatenate([self.buf, np.asarray(chunk, dtype=np.float32)])
        out = []
        while len(self.buf) >= self.n:
            out.append(self.buf[:self.n].copy())
            self.buf = self.buf[self.n:]
        return out


def process_window(audio, tracker, spk, asr):
    """Traite une fenêtre audio. Retourne True si elle a été comptée."""
    db = to_db(audio)
    if db < C.SILENCE_DB:
        return False
    who, _ = spk.identify(audio)
    t = asr.transcribe(audio)
    tracker.add(who, db, classify(t), t.text, t.language)
    return True


def _run_mic(tracker, stop_event):
    """Capture continue du micro + traitement en parallèle (aucune perte d'audio
    tant que le PC suit ; si la file déborde, la plus ancienne fenêtre est
    abandonnée et comptée dans tracker.dropped)."""
    import sounddevice as sd
    from .asr import ASR
    from .speakers import SpeakerID

    tracker.status = "Chargement des modèles (1er lancement : plusieurs minutes)..."
    spk, asr = SpeakerID(), ASR()          # chargement des modèles avant d'écouter
    tracker.status = "Écoute en cours"
    n = int(C.WINDOW_S * C.SAMPLE_RATE)
    q = queue.Queue(maxsize=C.QUEUE_MAX)
    windower = Windower(n)
    tracker.dropped = 0

    def on_audio(indata, frames, time_info, status):
        for win in windower.push(indata[:, 0]):
            try:
                q.put_nowait(win)
            except queue.Full:
                try:
                    q.get_nowait()          # on abandonne la plus ancienne
                except queue.Empty:
                    pass
                q.put_nowait(win)
                tracker.dropped += 1

    with sd.InputStream(samplerate=C.SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=1024, callback=on_audio):
        while not stop_event.is_set():
            try:
                win = q.get(timeout=0.5)
            except queue.Empty:
                continue
            process_window(win, tracker, spk, asr)

def run_mic(tracker, stop_event):
    try:
        _run_mic(tracker, stop_event)
    except Exception as e:
        tracker.status = f"ERREUR : {type(e).__name__} : {e}"
        raise
    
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