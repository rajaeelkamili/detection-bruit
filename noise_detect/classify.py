from dataclasses import dataclass
from . import config as C


@dataclass
class Transcript:
    text: str
    no_speech_prob: float
    avg_logprob: float
    language: str = "?"


def classify(t: Transcript) -> str:
    """Retourne 'information' ou 'bruit'.

    HYPOTHÈSE à faire valider par le prof : une fenêtre est de l'information
    si Whisper y reconnaît de la parole fiable avec assez de mots.
    """
    words = len(t.text.split())
    if (words >= C.MIN_WORDS
            and t.no_speech_prob <= C.MAX_NO_SPEECH_PROB
            and t.avg_logprob >= C.MIN_AVG_LOGPROB):
        return "information"
    return "bruit"
