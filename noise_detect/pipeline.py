import ctypes.util
import queue
import random
import sys
import threading
import time

import numpy as np

from . import config as C
from . import dsp
from . import relevance
from .classify import classify
from .levels import to_db
from .segmenter import Segmenter


class Windower:
    """Découpe un flux audio continu en fenêtres de n échantillons (ancienne méthode)."""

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

class LiveCaptioner:
    """Texte provisoire pendant que quelqu'un parle : on garde seulement le dernier extrait reçu et on
    le transcrit s'il n'y a rien de plus important à faire (les phrases finies passent en priorité)."""

    def __init__(self, tracker, spk, asr):
        self.tracker, self.spk, self.asr = tracker, spk, asr
        self.q = queue.Queue(maxsize=1)

    def submit(self, audio):
        try:
            self.q.put_nowait(audio)
        except queue.Full:
            try:
                self.q.get_nowait()                 # on jette l'ancien extrait : le plus récent suffit
            except queue.Empty:
                pass
            self.q.put_nowait(audio)

    def step(self, timeout=0.5):
        try:
            audio = self.q.get(timeout=timeout)
        except queue.Empty:
            return False
        t = self.tracker
        if getattr(t, "processing", False) or getattr(t, "pending", 0) or not getattr(t, "speaking", False):
            return False
        try:
            who = self.spk.identify(audio)[0]
            text, _ = self.asr.transcribe_live(audio)
        except Exception:                           # un texte provisoire raté n'est pas grave
            return False
        if text.strip():
            t.live = {"who": who, "text": text.strip(), "t": time.time()}
        return True
    
def process_segment(audio, tracker, spk, asr):
    """Traite une phrase : dB, analyse acoustique, transcription, qui parle, décision.
    Retourne True si le segment a été compté. Les durées de chaque étape sont gardées dans
    tracker.timing pour savoir où part le temps."""
    t0 = time.time()
    db = to_db(audio)
    if db < C.SILENCE_DB:
        tracker.live = None
        return False
    acoustic = dsp.decide(dsp.analyze(audio))          # 'bruit' | 'cri' | 'parole?'
    t1 = time.time()
    t = asr.transcribe(audio)
    t2 = time.time()
    label = classify(t)
    words = len(t.text.split())
    # Un son jugé « bruit » par l'acoustique n'a pas de voix à identifier, SAUF si Whisper y a reconnu
    # de la vraie parole (voix basse, salle bruyante) : on identifie alors la personne.
    speech_like = acoustic != "bruit" or (label == "information" and words >= C.MIN_WORDS)
    who = spk.identify(audio)[0] if speech_like else "Inconnu"
    t3 = time.time()
    tracker.timing = {"audio": len(audio) / C.SAMPLE_RATE, "acoustique": t1 - t0, "voix": t3 - t2,
                      "texte": t2 - t1, "passes": getattr(asr, "last_passes", 1)}
    if acoustic == "bruit" and label == "information" and words < C.MIN_WORDS_ACOUSTIC_BRUIT:
        label = "bruit"                                 # texte court inventé sur du bruit
    elif acoustic == "cri" and label != "information":
        label = "cri"                                   # son soutenu / cri sans parole
    note = ""
    if label == "information" and C.TOPIC_FILTER:       # parole fiable : est-ce dans la discussion ?
        label, note = relevance.judge(t.text, who, tracker)
    tracker.add(who, db, label, t.text, t.language, note, dur=len(audio) / C.SAMPLE_RATE)
    tracker.live = None                                 # le texte final remplace le texte provisoire
    return True

process_window = process_segment                        # ancien nom, conservé


_ASR_CACHE = {}
_LOAD_LOCK = threading.Lock()


def _load_models():
    """Whisper n'est chargé qu'une fois, même si on clique plusieurs fois sur Démarrer
    (évite « failed to allocate memory »). Les profils vocaux sont relus à chaque démarrage."""
    from . import asr as asr_mod
    from .speakers import make_speaker_id
    with _LOAD_LOCK:
        # On garde une référence stable : si `_ASR_CACHE` est remplacé pendant le chargement
        # (tests, ou redémarrage du module), le modèle chargé va dans le cache capturé au
        # départ au lieu d'écraser le nouveau. Sans cela, un thread de capture encore actif
        # pouvait réinjecter un vrai Whisper dans le cache du test.
        cache = _ASR_CACHE
        if "asr" not in cache:
            cache["asr"] = asr_mod.ASR()
        return make_speaker_id(), cache["asr"]


def _load_sounddevice():
    """Importe sounddevice, mais seulement si PortAudio est présent.

    Sur un runner Linux sans libportaudio2, l'import lève OSError *et* laisse le
    module natif à moitié initialisé (le processus plantait ensuite en SIGSEGV
    à l'arrêt). On vérifie donc la bibliothèque avant d'importer.
    """
    if sys.platform.startswith("linux") and not ctypes.util.find_library("portaudio"):
        raise OSError("PortAudio library not found (installer libportaudio2)")
    import sounddevice

    return sounddevice


def _run_mic(tracker, stop_event):
    """Capture continue + découpage par phrase + traitement en parallèle.
    Si le traitement prend du retard, la plus ancienne phrase est abandonnée
    (compteur tracker.dropped)."""
    try:
        sd = _load_sounddevice()
    except (ImportError, OSError) as e:
        # Pas de matériel / de bibliothèque audio : on l'affiche proprement au
        # lieu de laisser le thread du micro mourir sur une exception non gérée.
        tracker.status = (
            f"Micro indisponible : {type(e).__name__} ({e}). "
            "Sur Linux, installer PortAudio (libportaudio2)."
        )
        return

    tracker.status = "Chargement des modèles (1er lancement : plusieurs minutes)..."
    spk, asr = _load_models()
    ready = f"Écoute en cours · voix : {spk.name} · Whisper {asr.model_name}"
    tracker.status = ready
    if stop_event.is_set():                     # un autre démarrage a pris la suite
        return
    tracker.dropped = 0
    live = None                                 # texte provisoire (Vosk ou Whisper)
    audio_q = queue.Queue()
    seg_q = queue.Queue(maxsize=C.QUEUE_MAX)

    def on_audio(indata, frames, time_info, status):
        audio_q.put(indata[:, 0].copy())

    def worker():
        while not stop_event.is_set():
            try:
                seg = seg_q.get(timeout=0.5)
            except queue.Empty:
                continue
            tracker.processing = True
            t0 = time.time()
            try:
                process_segment(seg, tracker, spk, asr)
                tracker.status = ready
            except Exception as e:                      # un segment raté ne doit pas tout arrêter
                tracker.status = f"ERREUR (segment ignoré) : {type(e).__name__} : {e}"
            finally:
                tracker.processing = False
                tracker.last_proc_s = time.time() - t0
                tracker.live = None
                if hasattr(live, "reset_who"):
                    live.reset_who()

    threading.Thread(target=worker, daemon=True).start()
    segmenter = Segmenter()
    from noise_detect.stream_asr import StreamCaptioner, find_model
    model = find_model()
    if model:                                   # texte en flux continu (Vosk), mot après mot
        try:
            live = StreamCaptioner(model, tracker, spk, stop_event, lambda _live: None)
        except Exception as e:
            tracker.status = f"{ready} (Vosk indisponible : {type(e).__name__})"
    if live is None and C.LIVE_CAPTIONS:        # sinon texte provisoire par Whisper
        live = LiveCaptioner(tracker, spk, asr)
        def live_worker():
            while not stop_event.is_set():
                live.step()
        threading.Thread(target=live_worker, daemon=True).start()
    every = max(1, int(C.LIVE_EVERY_S * C.SAMPLE_RATE / C.BLOCK))
    since = 0
    with sd.InputStream(samplerate=C.SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=C.BLOCK, callback=on_audio):
        while not stop_event.is_set():
            try:
                block = audio_q.get(timeout=0.5)
            except queue.Empty:
                continue
            done, tracker.speaking = segmenter.push(block)
            tracker.pending = seg_q.qsize()
            if hasattr(live, "feed"):                         # son envoyé à Vosk (flux continu)
                live.feed((np.clip(block, -1, 1) * 32767).astype(np.int16).tobytes(), tracker.speaking)
            if live and tracker.speaking:                    # texte provisoire toutes les ~1,5 s de parole
                since += 1
                if since >= every:
                    snap = segmenter.snapshot()
                    if snap is not None and len(snap) >= C.LIVE_MIN_S * C.SAMPLE_RATE:
                        live.submit(snap)
                    since = 0
            elif not tracker.speaking:
                since = 0
            if done is not None:
                try:
                    seg_q.put_nowait(done)
                except queue.Full:
                    try:
                        seg_q.get_nowait()              # on abandonne la plus ancienne
                    except queue.Empty:
                        pass
                    seg_q.put_nowait(done)
                    tracker.dropped += 1


def run_mic(tracker, stop_event):
    try:
        _run_mic(tracker, stop_event)
    except Exception as e:
        tracker.status = f"ERREUR : {type(e).__name__} : {e}"
        raise


DEMO_LINES = [
    ("Le relais permet de commander une lampe avec l'ESP32", "information"),
    ("La fréquence d'échantillonnage doit respecter la condition de Shannon", "information"),
    ("Pourquoi le transistor est placé avant le relais ?", "information"),
    ("Le capteur de température envoie une tension à l'ADC", "information"),
    ("L'autonomie dépend de la consommation moyenne de la batterie", "information"),
    ("Le niveau sonore en décibels est affiché sur le tableau de bord", "information"),
    ("هذا مثال بسيط للتجربة", "information"),
    ("Tu as vu le match hier soir avec tout le monde", "bavardage"),
    ("On mange où après le cours aujourd'hui", "bavardage"),
    ("J'ai oublié mon chargeur à la maison", "bavardage"),
    ("hmm", "bruit"),
]


def run_demo(tracker, stop_event):
    """Données simulées : permet de développer le tableau de bord sans micro."""
    while not stop_event.is_set():
        who = random.choice(C.SPEAKERS)
        text, label = random.choice(DEMO_LINES)
        tracker.add(who, random.uniform(40, 95), label, text, "demo", dur=random.uniform(2.0, 5.0))
        time.sleep(0.5)


def run_demo_audio(tracker, stop_event, path):
    """Analyse un fichier audio (WAV/FLAC, 16 kHz) comme s'il venait du micro."""
    import os
    import soundfile as sf
    tracker.status = "Chargement des modèles..."
    spk, asr = _load_models()
    ready = f"Analyse audio · voix : {spk.name} · Whisper {asr.model_name}"
    tracker.status = ready
    if stop_event.is_set():
        return
    try:
        data, sr = sf.read(path, dtype="float32")
    except Exception as e:
        tracker.status = f"ERREUR lecture fichier : {e}"
        return
    if data.ndim > 1:
        data = data.mean(axis=1)
    if sr != C.SAMPLE_RATE:
        tracker.status = f"ERREUR : fréquence {sr} Hz (attendu {C.SAMPLE_RATE})"
        return
    tracker.dropped = 0
    audio_q = queue.Queue()
    seg_q = queue.Queue(maxsize=C.QUEUE_MAX)
    def worker():
        while not stop_event.is_set():
            try:
                seg = seg_q.get(timeout=0.5)
            except queue.Empty:
                continue
            tracker.processing = True
            t0 = time.time()
            try:
                process_segment(seg, tracker, spk, asr)
                tracker.status = ready
            except Exception as e:
                tracker.status = f"ERREUR (segment ignoré) : {type(e).__name__} : {e}"
            finally:
                tracker.processing = False
                tracker.last_proc_s = time.time() - t0
                tracker.live = None
    threading.Thread(target=worker, daemon=True).start()
    segmenter = Segmenter()
    blocksize = C.BLOCK
    idx = 0
    n = len(data)
    while idx < n and not stop_event.is_set():
        chunk = data[idx:idx + blocksize]
        idx += blocksize
        if len(chunk) < blocksize:
            chunk = np.pad(chunk, (0, blocksize - len(chunk)))
        done, tracker.speaking = segmenter.push(chunk)
        tracker.pending = seg_q.qsize()
        if done is not None:
            try:
                seg_q.put_nowait(done)
            except queue.Full:
                try:
                    seg_q.get_nowait()
                except queue.Empty:
                    pass
                seg_q.put_nowait(done)
                tracker.dropped += 1
        time.sleep(blocksize / C.SAMPLE_RATE * 0.5)
    time.sleep(2.0)
    tracker.status = "Terminé"
