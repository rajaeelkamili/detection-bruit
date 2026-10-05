import sounddevice as sd
from noise_detect import config as C
from noise_detect.asr import ASR
from noise_detect.classify import classify
from noise_detect.levels import to_db

asr = ASR()   # le premier lancement télécharge le modèle
print("Prêt.")
while True:
    input("Entrée, puis parlez 3 secondes (Ctrl+C pour quitter)...")
    r = sd.rec(int(C.WINDOW_S * C.SAMPLE_RATE), samplerate=C.SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    t = asr.transcribe(r[:, 0])
    print(f"{to_db(r[:, 0]):.0f} dB | langue={t.language} | no_speech={t.no_speech_prob:.2f} "
          f"| logprob={t.avg_logprob:.2f} | {classify(t).upper()} | « {t.text} »")