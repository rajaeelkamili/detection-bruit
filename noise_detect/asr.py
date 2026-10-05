import numpy as np
from . import config as C
from .classify import Transcript


class ASR:
    def __init__(self):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(C.WHISPER_MODEL, device="cpu", compute_type="int8")

    def transcribe(self, audio: np.ndarray) -> Transcript:
        segs, info = self.model.transcribe(audio.astype("float32"), language=None,
                                           vad_filter=True)
        segs = list(segs)
        if not segs:
            return Transcript("", 1.0, -5.0, info.language)
        return Transcript(
            " ".join(s.text.strip() for s in segs),
            max(s.no_speech_prob for s in segs),
            sum(s.avg_logprob for s in segs) / len(segs),
            info.language,
        )
