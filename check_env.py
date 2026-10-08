import importlib

from noise_detect.speakers import _stub_webrtcvad

_stub_webrtcvad()
checks = ["numpy", "scipy", "sounddevice", "streamlit", "torch",
          "ctranslate2", "av", "faster_whisper", "resemblyzer"]
ko = []
for name in checks:
    try:
        importlib.import_module(name)
        print(f"OK     {name}")
    except Exception as e:
        ko.append(name)
        print(f"ECHEC  {name} : {str(e).splitlines()[0][:90]}")
print("\nPC UTILISABLE POUR LE MODE MICRO" if not ko else f"\nBloqué : {', '.join(ko)}")