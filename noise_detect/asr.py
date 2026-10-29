import threading

import numpy as np
from . import config as C
from .classify import Transcript
from .compat import stub_av


def pick_language(all_probs, allowed):
    """Meilleure langue parmi `allowed` à partir des probabilités de Whisper
    (liste de (langue, proba) ou dict). Retourne None si rien d'exploitable."""
    items = all_probs.items() if isinstance(all_probs, dict) else all_probs
    best = [(lang, p) for lang, p in items if lang in allowed]
    return max(best, key=lambda x: x[1])[0] if best else None


class ASR:
    _lock = threading.Lock()              # un seul calcul Whisper à la fois (texte final et texte provisoire)
    last_language = None

    def __init__(self):
        stub_av()                              # contourne `av` si Windows le bloque
        from faster_whisper import WhisperModel
        last = None
        # Si la mémoire manque (« mkl_malloc: failed to allocate memory »), on essaie un modèle plus petit
        for name in dict.fromkeys([C.WHISPER_MODEL, "base", "tiny"]):
            try:
                self.model = WhisperModel(name, device="cpu", compute_type="int8",
                                          cpu_threads=C.WHISPER_THREADS)
                self.model_name = name
                return
            except RuntimeError as e:
                last = e
        raise last

    def _run(self, audio, language):
        with ASR._lock:
            segs, info = self.model.transcribe(audio, language=language, beam_size=C.WHISPER_BEAM,
                                               vad_filter=C.WHISPER_VAD)
            return list(segs), info

    def transcribe_live(self, audio: np.ndarray):
        """Texte provisoire d'une phrase en cours : un seul passage, sans nouvel essai de langue.
        Utilise la langue de la dernière phrase finale si elle est autorisée. Retourne (texte, langue)."""
        lang = self.last_language if self.last_language in C.LANGUAGES else None
        segs, info = self._run(audio.astype("float32"), lang)
        return " ".join(s.text.strip() for s in segs), info.language

    def transcribe(self, audio: np.ndarray) -> Transcript:
        """Une seule passe dans le cas normal : Whisper détecte la langue pendant la transcription.
        Seulement si la langue détectée n'est pas autorisée (ex. darija pris pour de l'albanais),
        on relance avec la meilleure langue autorisée."""
        audio = audio.astype("float32")
        self.last_passes = 1
        segs, info = self._run(audio, None)
        if C.LANGUAGES and info.language not in C.LANGUAGES:
            better = pick_language(getattr(info, "all_language_probs", None) or [], C.LANGUAGES)
            if better is None:                                   # repli : détection explicite
                try:
                    _, _, probs = self.model.detect_language(audio)
                    better = pick_language(probs, C.LANGUAGES)
                except Exception:
                    better = None
            if better:
                segs, info = self._run(audio, better)
                self.last_passes = 2
        self.last_language = info.language
        if not segs:
            return Transcript("", 1.0, -5.0, info.language)
        return Transcript(
            " ".join(s.text.strip() for s in segs),
            max(s.no_speech_prob for s in segs),
            sum(s.avg_logprob for s in segs) / len(segs),
            info.language,
        )