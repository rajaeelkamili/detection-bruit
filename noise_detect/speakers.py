"""Empreinte vocale : enregistrement des profils H1..H4 puis identification."""
import os
import numpy as np
from . import config as C

PROFILE_DIR = os.path.join(os.path.dirname(__file__), "..", "profiles")


class SpeakerID:
    def __init__(self):
        from resemblyzer import VoiceEncoder  # import tardif (lourd)
        self.enc = VoiceEncoder()
        self.profiles = {}
        for name in C.SPEAKERS:
            p = os.path.join(PROFILE_DIR, f"{name}.npy")
            if os.path.exists(p):
                self.profiles[name] = np.load(p)

    def embed(self, audio):
        from resemblyzer import preprocess_wav
        return self.enc.embed_utterance(preprocess_wav(audio, source_sr=C.SAMPLE_RATE))

    def enroll(self, name, audio):
        os.makedirs(PROFILE_DIR, exist_ok=True)
        e = self.embed(audio)
        np.save(os.path.join(PROFILE_DIR, f"{name}.npy"), e)
        self.profiles[name] = e

    def identify(self, audio):
        """Retourne (nom, score). 'Inconnu' si sous le seuil."""
        if not self.profiles:
            return "Inconnu", 0.0
        e = self.embed(audio)
        best = max(self.profiles.items(), key=lambda kv: float(np.dot(e, kv[1])))
        score = float(np.dot(e, best[1]))   # embeddings déjà normalisés
        return (best[0] if score >= C.SIM_THRESHOLD else "Inconnu"), score
