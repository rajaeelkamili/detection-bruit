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
    def __init__(self):
        stub_av()                              # contourne `av` si Windows le bloque
        from faster_whisper import WhisperModel
        last = None
        # Si la mémoire manque (« mkl_malloc: failed to allocate memory »), on essaie un modèle plus petit
        for name in dict.fromkeys([C.WHISPER_MODEL, "base", "tiny"]):
            try:
                self.model = WhisperModel(name, device="cpu", compute_type="int8")
                self.model_name = name
                return
            except RuntimeError as e:
                last = e
        raise last

    def _language(self, audio):
        """Langue choisie parmi C.LANGUAGES (évite « albanais » pour du darija)."""
        try:
            _, _, probs = self.model.detect_language(audio)
            return pick_language(probs, C.LANGUAGES)
        except Exception:
            return None                        # repli : détection automatique

    def transcribe(self, audio: np.ndarray) -> Transcript:
        audio = audio.astype("float32")
        segs, info = self.model.transcribe(audio, language=self._language(audio),
                                           vad_filter=C.WHISPER_VAD)
        segs = list(segs)
        if not segs:
            return Transcript("", 1.0, -5.0, info.language)
        return Transcript(
            " ".join(s.text.strip() for s in segs),
            max(s.no_speech_prob for s in segs),
            sum(s.avg_logprob for s in segs) / len(segs),
            info.language,
        )