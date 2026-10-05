# Système de détection de bruit (IoT – Pr. Bousmah)

Entrée : micro. Sortie : tableau de bord avec, pour chaque personne,
le niveau (dB), le % de bruit et le % d'information.

## Installation (Python 3.10+)
    pip install -r requirements.txt

## Essai immédiat, sans micro
    streamlit run app.py      # choisir « Démo (simulation) » puis Démarrer

## Utilisation réelle
1. Enregistrer l'empreinte vocale de chaque membre (10 s chacun) :
       python -m noise_detect.enroll H1
       python -m noise_detect.enroll H2   # etc.
   (Renommez H1..H4 par vos prénoms dans `noise_detect/config.py`.)
2. `streamlit run app.py`, choisir « Micro », Démarrer.
   Le premier lancement télécharge les modèles Whisper (connexion Internet).

## Étalonnage du niveau en dB
Le micro d'un PC ne mesure pas des dB SPL absolus. Pour étalonner :
1. Mettez un bruit constant (ex. musique) et lisez la valeur sur un
   sonomètre (appli téléphone) placé près du micro.
2. Lancez : `python -c "from noise_detect.levels import *;import sounddevice as sd;r=sd.rec(48000,16000,1);sd.wait();print(rms_dbfs(r[:,0]))"`
3. `CALIB_OFFSET_DB = valeur_sonomètre - valeur_dBFS` dans `config.py`.

## Comment les mesures sont calculées
- Audio découpé en fenêtres de 3 s ; une fenêtre sous 35 dB est du silence (ignorée).
- Personne = locuteur le plus proche parmi les profils (sinon « Inconnu »).
- Information = parole reconnue par Whisper, fiable, avec au moins 3 mots ;
  sinon bruit. **Hypothèse à faire valider par le professeur.**
- Noise % + Information % = 100 % des fenêtres actives de la personne.

## Tests
    python -m pytest tests

## État
Testés : calcul des dB, classification, cumul des statistiques, pipeline (avec faux modèles).
Non testés ici : micro, Whisper et Resemblyzer (à valider sur vos PC).
