"""Texte provisoire en flux continu avec Vosk, pendant que l'on parle.

Vosk reconnaît la parole au fil de l'eau (mot après mot, avec un retard de quelques centaines de
millisecondes) mais il est moins précis que Whisper, et il invente des mots sur le bruit de fond.
Il ne reçoit donc le son que pendant que le détecteur de parole juge que quelqu'un parle. Le texte
provisoire est ensuite remplacé par la phrase finale de Whisper, qui reste la référence.
"""
from __future__ import annotations

import json
import os
import queue
import threading
import time
from collections import deque
from pathlib import Path

DEFAULT_MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "vosk-model-small-fr-0.22"
_RESET = None                                   # marqueur « fin de phrase » dans la file audio


def find_model() -> str | None:
    """Dossier du modèle Vosk : variable VOSK_MODEL_PATH, sinon models/vosk-model-small-fr-0.22."""
    for candidate in (os.environ.get("VOSK_MODEL_PATH"), DEFAULT_MODEL_DIR):
        if candidate and Path(candidate).is_dir():
            return str(candidate)
    return None


class VoskStream:
    """Reconnaissance en flux : on donne des paquets PCM 16 bits mono 16 kHz, on lit le texte partiel."""

    def __init__(self, model_path: str, sample_rate: int = 16000):
        from vosk import KaldiRecognizer, Model, SetLogLevel

        SetLogLevel(-1)
        self.rec = KaldiRecognizer(Model(model_path), sample_rate)

    def feed(self, pcm_int16: bytes) -> tuple[str, bool]:
        """Retourne (texte, fin_de_phrase)."""
        if self.rec.AcceptWaveform(pcm_int16):
            return json.loads(self.rec.Result()).get("text", ""), True
        return json.loads(self.rec.PartialResult()).get("partial", ""), False

    def reset(self):
        self.rec.Reset()


class StreamCaptioner:
    """Texte provisoire en continu + identification rapide de la personne qui parle."""

    def __init__(self, model_path, tracker, spk, stop_event, on_live, sample_rate: int = 16000):
        self.vosk = VoskStream(model_path, sample_rate)
        self.tracker, self.spk, self.stop, self.on_live = tracker, spk, stop_event, on_live
        self.alive = True
        self.who = None
        self.lag_s = 0.0                                     # retard de traitement de Vosk
        self.debug = os.environ.get("VOSK_DEBUG") == "1"
        self.pre: deque = deque(maxlen=10)                   # ~0,3 s avant le début de la parole
        self.was_speaking = False
        self.chunks: queue.Queue = queue.Queue(maxsize=300)
        self.slot: queue.Queue = queue.Queue(maxsize=1)      # dernier extrait à identifier
        threading.Thread(target=self._run_text, daemon=True, name="vosk-live").start()
        threading.Thread(target=self._run_who, daemon=True, name="vosk-who").start()

    # --- appelé par le flux audio, un bloc à la fois (ne bloque jamais) ---
    def feed(self, pcm_int16: bytes, speaking: bool = True):
        """Le son n'est envoyé à Vosk que pendant la parole (sinon il invente du texte sur le bruit)."""
        if speaking:
            if not self.was_speaking:                        # début de phrase : on rejoue le début manqué
                for old in self.pre:
                    self._put((time.time(), old))
                self.pre.clear()
            self._put((time.time(), pcm_int16))
        else:
            self.pre.append(pcm_int16)
            if self.was_speaking:                            # fin de phrase : Vosk repart de zéro
                self._put(_RESET)
        self.was_speaking = speaking

    def _put(self, item):
        try:
            self.chunks.put_nowait(item)
        except queue.Full:
            pass

    def submit(self, audio):
        """Même rôle que LiveCaptioner.submit : on garde seulement l'extrait le plus récent."""
        try:
            self.slot.put_nowait(audio)
        except queue.Full:
            try:
                self.slot.get_nowait()
            except queue.Empty:
                pass
            self.slot.put_nowait(audio)

    def reset_who(self):
        self.who = None

    def close(self):
        self.alive = False

    # --- fils de calcul ---
    def _running(self) -> bool:
        return self.alive and not self.stop.is_set()

    def _run_text(self):
        last, last_log = "", 0.0
        while self._running():
            try:
                batch = [self.chunks.get(timeout=0.3)]
            except queue.Empty:
                continue
            while True:                                      # tout ce qui attend est traité d'un coup :
                try:                                         # le retard ne peut pas s'accumuler
                    batch.append(self.chunks.get_nowait())
                except queue.Empty:
                    break
            buf: list = []
            for item in batch:
                if item is _RESET:                           # fin de phrase : on oublie le texte partiel
                    last = self._publish(buf, last)
                    buf = []
                    try:
                        self.vosk.reset()
                    except Exception:
                        pass
                    last = ""
                else:
                    buf.append(item)
            last = self._publish(buf, last)
            if self.debug and time.time() - last_log > 1.0:
                last_log = time.time()
                print(f"[Vosk] retard de traitement : {self.lag_s * 1000:.0f} ms", flush=True)

    def _publish(self, items, last: str) -> str:
        """Envoie les blocs à Vosk et publie le texte provisoire s'il a changé."""
        if not items:
            return last
        text = self._decode(items)
        if not text or (text == last and getattr(self.tracker, "live", None)):
            return last
        self.tracker.live = {"who": self.who or "", "text": text, "t": time.time()}
        self.on_live(self.tracker.live)
        return text

    def _decode(self, items) -> str:
        data = b"".join(b for _, b in items)
        try:
            text, _final = self.vosk.feed(data)
        except Exception:
            return ""
        self.lag_s = time.time() - items[-1][0]
        text = text.strip()
        return text if len(text) >= 2 else ""

    def _run_who(self):
        while self._running():
            try:
                audio = self.slot.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self.who = self.spk.identify(audio)[0]
            except Exception:
                pass