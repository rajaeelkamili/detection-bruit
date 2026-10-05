# Système de détection de bruit (IoT – Pr. Bousmah)

Équipe : Rajae, Houda, Ibtissam, Safaa.
Entrée : micro. Sortie : tableau de bord avec, pour chaque personne,
le niveau (dB), le % de bruit et le % d'information.

## 1. Installation sous Windows (Python 3.12 obligatoire)

Python 3.14 est trop récent pour plusieurs bibliothèques. Dans PowerShell :

    winget install Python.Python.3.12        # une seule fois, puis rouvrir PowerShell

    git clone https://github.com/rajaeelkamili/detection-bruit.git
    cd detection-bruit
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install webrtcvad-wheels
    pip install resemblyzer --no-deps
    pip install numpy scipy librosa torch sounddevice streamlit faster-whisper pytest

Si l'activation est refusée : `Set-ExecutionPolicy -Scope Process Bypass`,
puis refaire l'activation.
N'utilisez pas `pip install -r requirements.txt` : il tente d'installer
`webrtcvad` et échoue sans compilateur C++.

Vérification :

    python -m pytest tests        # doit afficher 4 passed
    streamlit run app.py          # choisir « Démo (simulation) », puis Démarrer

## 2. Travailler avec Git (une branche par personne)

Première fois :

    git checkout -b prenom        # ex. git checkout -b houda

À chaque session de travail :

    git pull origin main          # récupérer le travail des autres
    # ... modifier VOTRE module ...
    git add .
    git commit -m "Description courte de ce qui a changé"
    git push -u origin prenom     # premier envoi de la branche
    git push                      # envois suivants

Ensuite, sur GitHub : bouton « Compare & pull request ». Une autre membre de
l'équipe relit, puis la fusionne dans `main`.
Pour éviter les conflits, travaillez surtout sur votre partie, et prévenez le
groupe avant de modifier les fichiers d'une autre.
Ne jamais envoyer `.venv/` ni les fichiers `profiles/*.npy` (déjà dans `.gitignore`).

## 3. Utilisation avec le micro

1. Étalonnage des dB (voir section 4).
2. Enregistrer l'empreinte vocale de chaque membre (10 s chacun, toutes ensemble
   sur le PC de la démo) :

       python -m noise_detect.enroll Rajae
       python -m noise_detect.enroll Houda
       python -m noise_detect.enroll Ibtissam
       python -m noise_detect.enroll Safaa

3. Vérifier l'identification : `python test_id.py` (le bon profil doit avoir un
   score nettement plus haut que les autres ; sinon ajuster `SIM_THRESHOLD`).
4. Vérifier la transcription : `python test_asr.py`.
5. Lancer `streamlit run app.py`, choisir « Micro », Démarrer.
   Le premier lancement télécharge le modèle Whisper (connexion Internet, plusieurs minutes).

## 4. Étalonnage du niveau en dB

Le micro d'un PC ne mesure pas des dB absolus. Il faut l'étalonner :

1. Placer un sonomètre (appli téléphone) près du micro, produire un bruit constant
   (musique ou voix qui répète « aaaa ») autour de 60 à 70 dB.
2. Lancer `python calibrate.py`, saisir la valeur du sonomètre, appuyer sur Entrée.
3. Copier la ligne `CALIB_OFFSET_DB = ...` affichée dans `noise_detect/config.py`.
4. Mesurer le silence de la salle avec `python mic_test.py` et régler `SILENCE_DB`
   environ 5 dB au-dessus (43 dB dans la salle de Rajae). À refaire si l'on change de salle.

## 5. Comment les mesures sont calculées

- Audio découpé en fenêtres de 3 s ; une fenêtre sous `SILENCE_DB` est du silence (ignorée).
- Personne = locuteur dont le profil est le plus proche ; sinon « Inconnu ».
- Information = parole reconnue par Whisper, fiable, d'au moins 3 mots ; sinon bruit.
  **Hypothèse à faire valider par le professeur.**
- Noise % + Information % = 100 % des fenêtres actives de la personne.
- Pendant que Whisper traite une fenêtre, l'audio qui passe est perdu : pour la démo,
  parler par tours.

## 6. Fichiers

| Fichier | Rôle |
|---|---|
| `app.py` | Tableau de bord Streamlit |
| `noise_detect/config.py` | Tous les réglages (noms, seuils, étalonnage) |
| `noise_detect/levels.py` | Calcul du niveau en dB |
| `noise_detect/speakers.py` | Empreinte vocale |
| `noise_detect/asr.py` | Transcription Whisper |
| `noise_detect/classify.py` | Règle information / bruit |
| `noise_detect/pipeline.py` | Chaîne complète + mode Démo |
| `test_asr.py`, `test_id.py`, `mic_test.py`, `calibrate.py` | Scripts de test |
| `tests/` | Tests automatiques (`python -m pytest tests`) |

## 7. Plan B pour la démo

- Mode « Démo (simulation) » dans le tableau de bord (marche sans micro).
- Vidéo d'écran du système fonctionnant en réel, enregistrée avant le 21/10.