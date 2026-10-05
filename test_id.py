import sounddevice as sd
from noise_detect import config as C
from noise_detect.speakers import SpeakerID

spk = SpeakerID()
print("Profils chargés :", list(spk.profiles))
while True:
    input("Entrée, puis parlez 3 secondes (Ctrl+C pour quitter)...")
    r = sd.rec(3 * C.SAMPLE_RATE, samplerate=C.SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    scores = {n: round(float(spk.embed(r[:, 0]) @ e), 2) for n, e in spk.profiles.items()}
    print("Scores :", scores, "->", spk.identify(r[:, 0]))