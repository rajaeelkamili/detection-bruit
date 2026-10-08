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
    - 3 mots ou plus : seuils normaux ;
    - 2 mots : seuils plus stricts (les hallucinations de Whisper sur du bruit
      sont souvent de 1 à 2 mots) ;
    - moins de 2 mots : bruit.
    """
    words = len(t.text.split())
    if words >= C.MIN_WORDS:
        ok = t.no_speech_prob <= C.MAX_NO_SPEECH_PROB and t.avg_logprob >= C.MIN_AVG_LOGPROB
    elif words >= C.MIN_WORDS_SHORT:
        ok = (t.no_speech_prob <= C.SHORT_MAX_NO_SPEECH
              and t.avg_logprob >= C.SHORT_MIN_AVG_LOGPROB)
    else:
        ok = False
    return "information" if ok else "bruit"