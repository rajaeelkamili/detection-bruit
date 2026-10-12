"""Usage : python -m noise_detect.enroll Prénom [secondes]   (15 s par défaut)"""
import sys

import sounddevice as sd

from . import config as C
from .speakers import make_speaker_id

name = sys.argv[1]
seconds = int(sys.argv[2]) if len(sys.argv) > 2 else 15
assert name in C.SPEAKERS, f"Nom inconnu : {C.SPEAKERS}"
print(f"Moteur : {C.SPEAKER_BACKEND}")
print(f"{name} : parlez normalement pendant {seconds} secondes...")
rec = sd.rec(seconds * C.SAMPLE_RATE, samplerate=C.SAMPLE_RATE, channels=1, dtype="float32")
sd.wait()
info = make_speaker_id().enroll(name, rec[:, 0])
print("Profil enregistré." + (f" ({info['images']} images de voix utilisées)" if info else ""))