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

Pour tester sur un autre PC sans réenregistrer : `git pull`, puis
`Copy-Item profils_equipe\*.gmm.npz profiles\` (moteur `gmm`). Les scores sont moins
fiables qu'avec des profils enregistrés sur le PC de la démo : le jour J, réenregistrer sur place.

## 4. Étalonnage du niveau en dB

Le micro d'un PC ne mesure pas des dB absolus. Il faut l'étalonner :

1. Placer un sonomètre (appli téléphone) près du micro, produire un bruit constant
   (musique ou voix qui répète « aaaa ») autour de 60 à 70 dB.
2. Lancer `python calibrate.py`, saisir la valeur du sonomètre, appuyer sur Entrée.
3. Copier la ligne `CALIB_OFFSET_DB = ...` affichée dans `noise_detect/config.py`.
4. Mesurer le silence de la salle avec `python mic_test.py` et régler `SILENCE_DB`
   environ 5 dB au-dessus (43 dB dans la salle de Rajae). À refaire si l'on change de salle.

## 5. Comment les mesures sont calculées

- Le micro est écouté en continu et l'audio est découpé en phrases (détection du
  début et de la fin de parole). Les phrases sous `SILENCE_DB` sont ignorées.
- Pour chaque phrase : niveau en dB (étalonné), analyse acoustique parole / bruit / cri
  (`dsp.py`), identification de la personne et transcription Whisper.
- Décision :
  - **Information** : parole reconnue de façon fiable, avec au moins 3 mots (2 mots
    seulement si Whisper est très sûr) ;
  - **Bruit** : le reste, y compris un texte court de moins de 4 mots quand l'analyse
    acoustique juge que c'est du bruit (Whisper invente souvent du texte sur du bruit) ;
  - **Cri** : son soutenu ou très aigu sans parole reconnue (badge orange).
- Noise % (bruit + cri) + Information % = 100 % des phrases de la personne.
- Si le traitement prend du retard, la plus ancienne phrase est abandonnée ; le
  compteur « abandonnées » est affiché dans le tableau de bord.
- **Hypothèse à faire valider par le professeur** : la définition d'« information ».

### Différence entre % par phrases et % par durée

Le tableau de bord affiche deux types de pourcentages pour chaque personne :

| Mesure | Définition | Exemple |
|---|---|---|
| **% par phrases** | Nombre de phrases information / nombre total de phrases | 1 phrase info + 1 phrase bruit = 50 % info |
| **% par durée** | Durée cumulée information / durée totale de parole | 9 s info + 1 s bruit = 90 % info |

Les deux mesures peuvent différer significativement : une longue phrase d'information
pèse autant qu'une courte dans le % par phrases, mais beaucoup plus dans le % par durée.
Le % par durée est plus représentatif du temps réellement consacré à chaque catégorie.

Le **temps de parole total** (format `2 min 10 s`) est également affiché par personne.
Il correspond à la somme des durées de toutes ses phrases (information + bruit + cri).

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
| `noise_detect/segmenter.py` | Découpage de l'audio en phrases |
| `noise_detect/dsp.py` | Analyse acoustique parole / bruit / cri |
| `test_asr.py`, `test_id.py`, `mic_test.py`, `calibrate.py` | Scripts de test |
| `tests/` | Tests automatiques (`python -m pytest tests`) |

## 7. Plan B pour la démo

- Mode « Démo (simulation) » dans le tableau de bord (marche sans micro).
- Vidéo d'écran du système fonctionnant en réel, enregistrée avant le 21/10.