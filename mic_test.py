import sounddevice as sd
from noise_detect.levels import to_db, rms_dbfs

print(sd.query_devices())   # repérez le numéro de votre micro
for _ in range(15):
    r = sd.rec(16000, samplerate=16000, channels=1, dtype="float32")
    sd.wait()
    print(f"{rms_dbfs(r[:, 0]):6.1f} dBFS  ->  {to_db(r[:, 0]):5.1f} dB")