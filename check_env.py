import importlib

from noise_detect.compat import stub_av
from noise_detect.speakers import _stub_webrtcvad

_stub_webrtcvad()
print("av bloqué -> remplacé par un module vide" if stub_av() else "av : OK")
from noise_detect import config as C

checks = ["numpy", "scipy", "sounddevice", "streamlit", "ctranslate2",
          "tokenizers", "onnxruntime", "huggingface_hub", "faster_whisper"]
if C.SPEAKER_BACKEND != "gmm":          # torch et resemblyzer ne servent qu'au moteur « resemblyzer »
    checks += ["torch", "resemblyzer"]
print(f"Moteur d'identification : {C.SPEAKER_BACKEND}")
ko = []
for name in checks:
    try:
        importlib.import_module(name)
        print(f"OK     {name}")
    except Exception as e:
        ko.append(name)
        print(f"ECHEC  {name} : {str(e).splitlines()[0][:90]}")
if not ko:
    print("\nPC UTILISABLE POUR LE MODE MICRO")
else:
    print(f"\nBloqué : {', '.join(ko)}")
    if ko == ["onnxruntime"]:
        print("-> mettre WHISPER_VAD = False dans noise_detect/config.py")