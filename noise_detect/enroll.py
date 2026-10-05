"""Usage : python -m noise_detect.enroll H1   (parlez 10 s quand demandé)"""
import sys
import sounddevice as sd
from . import config as C
from .speakers import SpeakerID

name = sys.argv[1]
assert name in C.SPEAKERS, f"Nom inconnu : {C.SPEAKERS}"
print(f"{name} : parlez normalement pendant 10 secondes...")
rec = sd.rec(10 * C.SAMPLE_RATE, samplerate=C.SAMPLE_RATE, channels=1, dtype="float32")
sd.wait()
SpeakerID().enroll(name, rec[:, 0])
print("Profil enregistré.")
