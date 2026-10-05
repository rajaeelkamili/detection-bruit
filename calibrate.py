import sounddevice as sd
from noise_detect.levels import rms_dbfs

ref = float(input("Valeur affichée par le sonomètre du téléphone (dB) : "))
input("Gardez le même bruit constant, puis Entrée (enregistrement de 5 s)...")
r = sd.rec(5 * 16000, samplerate=16000, channels=1, dtype="float32")
sd.wait()
dbfs = rms_dbfs(r[:, 0])
print(f"Mesuré : {dbfs:.1f} dBFS")
print(f"-> mettez  CALIB_OFFSET_DB = {ref - dbfs:.1f}  dans noise_detect/config.py")