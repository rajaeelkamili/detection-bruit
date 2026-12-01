"""Empreinte vocale : enregistrement des profils puis identification.

Resemblyzer importe `webrtcvad` au démarrage, or Windows (Application Control)
peut bloquer sa DLL. On n'en a pas besoin pour calculer une empreinte : si
l'import échoue, on le remplace par un module vide et on fait nous-mêmes le
prétraitement de l'audio.
"""
import os
import sys
import types

import numpy as np

from . import config as C

PROFILE_DIR = os.path.join(os.path.dirname(__file__), "..", "profiles")


def _stub_webrtcvad():
    try:
        import webrtcvad  # noqa: F401
    except ImportError:
        stub = types.ModuleType("webrtcvad")
        stub.Vad = None
        sys.modules["webrtcvad"] = stub


def prep(audio, target_dbfs=-30.0):
    """Prétraitement minimal : float32, volume remonté vers -30 dBFS (jamais baissé)."""
    wav = np.asarray(audio, dtype=np.float32)
    rms = float(np.sqrt(np.mean(wav ** 2))) if wav.size else 0.0
    if rms > 1e-9:
        gain_db = target_dbfs - 20.0 * np.log10(rms)
        if gain_db > 0:
            wav = wav * (10.0 ** (gain_db / 20.0))
    return np.clip(wav, -1.0, 1.0).astype(np.float32)


_ENCODER = None


def _encoder():
    """Le réseau Resemblyzer n'est chargé qu'une fois : avant, chaque test rapide et chaque
    enrôlement le rechargeait (plusieurs secondes d'attente à chaque clic)."""
    global _ENCODER
    if _ENCODER is None:
        _stub_webrtcvad()
        from resemblyzer import VoiceEncoder  # import tardif (lourd)
        _ENCODER = VoiceEncoder()
    return _ENCODER


class SpeakerID:
    name = "resemblyzer"
    default_threshold = property(lambda self: C.SIM_THRESHOLD)
    def __init__(self):
        self.enc = _encoder()
        self.profiles = {}
        for name in C.SPEAKERS:
            p = os.path.join(PROFILE_DIR, f"{name}.npy")
            if os.path.exists(p):
                self.profiles[name] = np.load(p)

    def embed(self, audio):
        return self.enc.embed_utterance(prep(audio))

    def enroll(self, name, audio):
        os.makedirs(PROFILE_DIR, exist_ok=True)
        e = self.embed(audio)
        np.save(os.path.join(PROFILE_DIR, f"{name}.npy"), e)
        self.profiles[name] = e

    def scores(self, audio):
        """Similarité de l'audio avec chaque profil enregistré : {nom: score}."""
        e = self.embed(audio)
        return {n: float(np.dot(e, p)) for n, p in self.profiles.items()}   # embeddings normalisés

    def identify(self, audio):
        """Retourne (nom, score). 'Inconnu' si sous le seuil."""
        if not self.profiles:
            return "Inconnu", 0.0
        s = self.scores(audio)
        best = max(s, key=s.get)
        return (best if s[best] >= C.SIM_THRESHOLD else "Inconnu"), s[best]



def make_speaker_id():
    """Choisit le moteur d'identification : config.SPEAKER_BACKEND ('resemblyzer' ou 'gmm').
    Si torch est bloqué par Windows, repli automatique sur le moteur 'gmm'. Sans choix explicite
    (variable SPEAKER_BACKEND), les profils GMM de l'équipe sont utilisés s'ils sont les seuls ;
    avec SPEAKER_BACKEND=resemblyzer, Resemblyzer est utilisé (et les voix réenregistrées avec lui)."""
    from .speakers_gmm import GmmSpeakerID
    explicit = getattr(C, "SPEAKER_BACKEND_EXPLICIT", False)
    if C.SPEAKER_BACKEND == "gmm" or (not explicit and _only_gmm_profiles()):
        return GmmSpeakerID()
    try:
        return SpeakerID()
    except (ImportError, OSError):              # ex. torch bloqué (WinError 4551)
        return GmmSpeakerID()


def _only_gmm_profiles(names=None, profile_dir=None):
    """True si les personnes n'ont QUE des profils GMM (.gmm.npz), aucun profil Resemblyzer (.npy).

    C'est le cas sur un nouvel ordinateur où l'on a copié profils_equipe/ : sans ce test,
    Resemblyzer (moteur par défaut) ne trouvait aucun profil et tout le monde était « Inconnu »
    (par exemple sur Mac, où torch fonctionne et où le repli automatique sur GMM n'a pas lieu)."""
    names = C.SPEAKERS if names is None else names
    d = PROFILE_DIR if profile_dir is None else profile_dir
    has = lambda ext: any(os.path.exists(os.path.join(d, f"{n}{ext}")) for n in names)
    return has(".gmm.npz") and not has(".npy")