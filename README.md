# SoundScope — Détection et analyse acoustique (IoT, Pr. BOUSMAH)

**Équipe :** Rajae, Houda, Ibtissam, Safaa.
**Objectif :** analyser le climat acoustique de la salle en temps réel. Pour chaque personne : niveau sonore (dB), part d'information, de bavardage et de bruit, transcription et synthèse IA.

## Vidéo de démonstration (5 min)

**[Regarder la vidéo de démonstration (MP4)](https://github.com/rajaeelkamili/detection-bruit/releases/download/demo-video-2026-12-19/SoundScope_demo_5min.mp4)** — voix off et sous-titres en français.

Le projet a **un seul moteur** (`noise_detect` : Whisper, identification des voix, calcul des pourcentages) et **trois interfaces** qui donnent les mêmes résultats.

| | Streamlit | React (web) | React Native (mobile) |
|---|---|---|---|
| Dossier | `app.py` | `frontend/` | `mobile/` |
| Passe par le backend FastAPI | non (moteur intégré) | oui | oui |
| Simulation, démarrer et arrêter | oui | oui | oui |
| Micro | micro du PC | micro du navigateur | micro du téléphone |
| Niveaux dB, % information, % bruit par personne | oui | oui | oui |
| Sous-titres en direct | mot après mot (Vosk), puis phrase finale Whisper | idem | idem |
| Voix de l'équipe | enregistrement et test | enregistrement et test | liste des profils |
| Résumé IA et export CSV | oui | oui | non |
| Rapport PDF de fin de séance | non | oui (onglet **Analyse IA**) | non |

Les sous-titres en direct demandent `LIVE_CAPTIONS=1` avec le micro (voir la section 6). En simulation, ils s'affichent sans réglage.

---

## 1. Prérequis

### Windows
1. **Python 3.12** (3.14 n'est pas encore compatible avec certaines bibliothèques audio) :
   ```powershell
   winget install Python.Python.3.12
   ```
2. **Node.js 18 ou plus** pour le web et le mobile (`node -v`). Sinon : version LTS sur [nodejs.org](https://nodejs.org/).
3. **Autoriser les scripts PowerShell**, si l'activation de `.venv` échoue :
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   ```

### macOS (Mac Intel ou Apple Silicon M1 à M4)
1. **Homebrew** (gestionnaire de paquets), s'il n'est pas déjà installé : suivre la commande donnée sur [brew.sh](https://brew.sh), puis fermer et rouvrir le Terminal.
2. **Python 3.12, Node.js, ffmpeg et Git** :
   ```bash
   brew install python@3.12 node ffmpeg git
   ```
3. **VS Code** (facultatif) : `brew install --cask visual-studio-code`. Pour pouvoir taper `code .` dans le Terminal : dans VS Code, `Cmd + Shift + P` → *Shell Command: Install 'code' command in PATH*.

Toutes les commandes macOS se tapent dans l'app **Terminal** (`Cmd + Espace`, taper « Terminal ») ou dans le terminal de VS Code (*Terminal → New Terminal*).

## 2. Installer le projet (une seule commande)

Le dépôt est privé : `git clone` demande un **jeton GitHub** (Personal Access Token) à la place du mot de passe,
ou bien se connecter une fois avec `gh auth login` (`brew install gh` sur Mac).

**Windows** (PowerShell) :
   ```powershell
   git clone https://github.com/rajaeelkamili/detection-bruit.git
   cd detection-bruit
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

**macOS / Linux** (Terminal) :
   ```bash
   git clone https://github.com/rajaeelkamili/detection-bruit.git
   cd detection-bruit
   bash setup.sh
   ```

Le script crée le `.venv` (Python 3.12), installe les bibliothèques Python et npm (web et mobile),
télécharge le modèle Vosk, copie les voix de l'équipe dans `profiles/` et crée `mobile/.env.local`
avec l'adresse IP de l'ordinateur. Il ne lance rien : voir la section 4.

<details>
<summary>Installation à la main sur Mac (si <code>setup.sh</code> échoue)</summary>

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp -n profils_equipe/* profiles/
cd frontend && npm install && cd ..
```
`requirements.txt` installe automatiquement `vosk==0.3.44` sur Mac (la 0.3.45 n'existe pas pour macOS).
</details>

> **Activer le `.venv`** avant chaque commande Python, dans chaque nouveau terminal :
> Windows `.venv\Scripts\activate` — macOS/Linux `source .venv/bin/activate`. L'invite commence alors par `(.venv)`.

## 3. Voix de l'équipe

Les profils vocaux (`profiles/*.npz`) ne sont **pas** dans Git. Le dossier `profils_equipe/` en contient une copie : sur un nouveau PC, avant le premier lancement :

```powershell
Copy-Item profils_equipe\* profiles\      # Windows
```
```bash
cp -n profils_equipe/* profiles/          # macOS / Linux
```

Les scores sont plus fiables avec des profils enregistrés sur le PC de la démonstration. Pour réenregistrer (15 s par défaut) :

```powershell
python -m noise_detect.enroll Rajae
python -m noise_detect.enroll Houda
python -m noise_detect.enroll Ibtissam
python -m noise_detect.enroll Safaa
```

Les profils sont des données personnelles : gardez le dépôt privé.

### Si les voix sont mal reconnues

Les profils de `profils_equipe/` ont été enregistrés sur un autre ordinateur et avec le moteur GMM (MFCC),
le moins précis des deux. Pour de bons résultats, **réenregistrer les 4 voix sur l'ordinateur de la démo,
avec le moteur Resemblyzer (réseau de neurones)** :

1. Lancer le backend en choisissant Resemblyzer :
   ```bash
   SPEAKER_BACKEND=resemblyzer python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```
   (PowerShell : `$env:SPEAKER_BACKEND = "resemblyzer"` puis la commande habituelle.)
2. Onglet **Voix de l'équipe** : enregistrer **chacune des 4 personnes** (25 s), dans la salle de la démo,
   à la distance habituelle du micro, en parlant normalement et sans longues pauses. Une personne non
   réenregistrée ne sera pas reconnue par Resemblyzer.
3. Vérifier avec le **test rapide** de chaque personne, puis mesurer avec l'onglet **Évaluation**
   (Streamlit) et appliquer le seuil conseillé.

Une fois les profils Resemblyzer (`profiles/*.npy`) créés, Resemblyzer est utilisé automatiquement,
sans la variable. Conseils : un micro externe posé au centre de la table fait plus de différence que tout
réglage ; deux personnes qui parlent en même temps ne peuvent pas être séparées.

Le seuil d'identification réglé depuis l'onglet « Voix de l'équipe » est enregistré dans
`profiles/threshold.json`. Ce fichier n'est pas dans Git : après un réglage sur le PC de la démo,
copiez-le dans `profils_equipe/` (ou sur chaque PC) pour que tout le monde profite du même seuil.

### Évaluer l'identification à quatre

L'onglet **📊 Évaluation** mesure la capacité du système à reconnaître et distinguer les voix,
condition par condition (distance, voix basse, langues, phrases courtes, chevauchement, inconnus).
Il calcule l'exactitude, l'EER, le FRR, le FAR, la marge entre le 1er et le 2e profil, la matrice
de confusion, et propose un seuil à appliquer.

1. Enregistrez les quatre voix le même jour, sur le PC de la démo, à 50 cm du micro.
2. Lancez C1 (référence), puis C2, C5 et C8. Ajoutez C3, C4, C6 et C7 si le temps le permet.
3. Appliquez le seuil conseillé, puis refaites C1 pour vérifier.
4. Enregistrez l'évaluation : elle sert de preuve et de comparaison entre séances (dossier
   `evaluations/`, ignoré par Git).
5. Le mode aveugle cache le résultat ; les trois autres pronostiquent avant la révélation
   (tableau machine vs humain).

Objectifs indicatifs : ≥ 90 % en C1, ≥ 75 % en C2/C5, rejet des inconnus ≥ 80 %, marge > 0,10.

## 4. Lancer le projet

### Interface Streamlit
```powershell
python -m streamlit run app.py
```

### Backend et web (deux terminaux)
**Terminal 1**, à la racine du projet, avec `.venv` activé :
```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
Vérification : `http://localhost:8000` doit afficher `"app":"SoundScope"`. Documentation de l'API : `http://localhost:8000/docs`.
Avant une démo, ouvrir `http://localhost:8000/health` : `"models": "ready"` veut dire que Whisper est chargé
(il se charge tout seul en arrière-plan au démarrage du backend ; compter 1 à 3 minutes la première fois).

**Terminal 2** :
```powershell
cd frontend
npm install
npm run dev
```
Ouvrir `http://localhost:5173`. Écrans : **Direct**, **Voix de l'équipe**, **Analyse IA**. Cliquer sur « Démarrer » : en simulation il n'y a rien à régler ; avec le micro, autoriser le micro dans le navigateur (le premier lancement charge Whisper, ce qui peut prendre plusieurs minutes).

### Mobile (React Native, Expo)
1. Sur l'ordinateur, lancer le backend en écoute sur le réseau :
   ```bash
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```
   - **Windows** : autoriser le port (PowerShell administrateur) :
     `New-NetFirewallRule -DisplayName "SoundScope 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow`
   - **macOS** : au premier lancement, macOS demande si Python peut accepter les connexions entrantes : répondre **Autoriser**.
2. L'adresse du backend est **intégrée à l'APK de démonstration**. Pour un lancement local (Metro ou `npx expo run:android`), la mettre dans `mobile/.env.local` (`EXPO_PUBLIC_API_URL=http://192.168.1.103:8000`, créé par le script d'installation). **Chaque personne y met sa propre adresse, sans la commiter.**
3. Le téléphone et le PC sont sur le même Wi-Fi. Test : `http://<adresse>:8000/` dans le navigateur du téléphone.
4. Le micro du téléphone est un module natif : **Expo Go ne suffit pas**. Installer l'APK autonome SoundScope (profil EAS `preview`, 65 Mo) :
   - le télécharger depuis la page **Releases** du dépôt GitHub (`SoundScope-1.0.0-mic.apk`) ou depuis le lien EAS fourni par Rajae ;
   - l'installer sur le téléphone Android (« Installer quand même » dans Play Protect) ;
   - l'ouvrir : **aucun serveur Metro n'est nécessaire**, l'adresse du backend est déjà dedans.
   Pour recompiler avec une autre adresse : renseigner `EXPO_PUBLIC_API_URL` dans le profil `preview` de `mobile/eas.json`, puis `npx eas-cli@latest build --profile preview --platform android`. En local avec un câble USB : `npx expo run:android`.
5. Dans l'application, onglet **« Micro du téléphone »** puis **« Démarrer avec le micro »**, et autoriser le micro. Ne pas confondre avec **« Simulation »**, qui génère de fausses phrases pour tester l'affichage.

> iPhone : l'application avec micro demande un build Android (EAS). Sur iPhone, utiliser Expo Go (`npx expo start --go`) : affichage seulement, sans micro du téléphone.

> Guide de répétition et de démonstration (checklist, plan B, dépannage) : [`docs/demo.md`](docs/demo.md).

## 5. Tests

```bash
python -m pytest tests            # moteur noise_detect et interface Streamlit
python -m pytest backend/tests    # backend FastAPI
cd frontend && npm run build      # compilation TypeScript du web (Windows : cd frontend; npm run build)
```
Tout doit passer. GitHub Actions lance aussi les tests Python sur **Windows, macOS et Linux** à chaque push sur `main`.

## 6. Réglages

Les réglages par variable d'environnement se définissent dans le terminal **avant** de lancer le backend (ou Streamlit),
et ne valent que pour ce terminal. La syntaxe dépend du système :

| Windows (PowerShell) | macOS / Linux |
|---|---|
| `$env:LIVE_CAPTIONS = "1"` | `export LIVE_CAPTIONS=1` |

- **Sous-titres en direct** : le texte s'affiche mot après mot avec Vosk (français), puis la phrase finale de Whisper le remplace.
  Le modèle (`models/vosk-model-small-fr-0.22`) est téléchargé par `setup.ps1` / `setup.sh`. Sans lui, le texte provisoire vient de Whisper
  (activer avec `LIVE_CAPTIONS=1`, avec 2 à 4 secondes de retard).
- **Résumé IA** : une clé gratuite suffit, à définir dans le terminal avant le lancement. Ne jamais la mettre dans un fichier du projet.
  ```powershell
  $env:GROQ_API_KEY = "..."      # Windows ; ou GEMINI_API_KEY, ou ANTHROPIC_API_KEY
  ```
  ```bash
  export GROQ_API_KEY="..."      # macOS / Linux
  ```
- **Modèle Whisper** : `small` par défaut (92 % de mots justes, arabe compris). Au premier lancement, il se télécharge
  (~480 Mo). Sur un ordinateur trop lent, revenir au modèle `base`, plus rapide mais moins précis : `WHISPER_MODEL=base`.
  Pour vérifier la qualité et la vitesse de la transcription sur un ordinateur (à faire sur le PC de la démo) :
  ```bash
  python check_transcription.py --auto     # macOS : la voix du Mac lit des phrases de test
  python check_transcription.py --micro    # vous lisez les phrases au micro (tous systèmes)
  ```
  Le résumé doit indiquer « temps réel OK » ; sinon, utiliser `WHISPER_MODEL=base`.
- **Filtre de silence de Whisper** (`WHISPER_VAD=1`) : Whisper ignore les passages sans voix, ce qui réduit les phrases
  inventées sur du bruit. Désactivé par défaut (onnxruntime peut être bloqué par Windows) ; fonctionne sur Mac et Linux.
  À tester pendant une répétition avant de l'utiliser en démo.
- **Préchargement de Whisper** : activé par défaut. `SOUNDSCOPE_PRELOAD=0` pour le désactiver (démarrage plus léger si l'on n'utilise que la simulation).
- **Jeton d'accès** (conseillé quand le backend écoute sur le réseau avec `--host 0.0.0.0`) :
  lancer le backend avec `SOUNDSCOPE_API_TOKEN=un-secret`, et mettre la même valeur dans `frontend/.env.local` :
  `VITE_API_TOKEN=un-secret` (puis relancer `npm run dev`). Le jeton protège aussi les WebSockets.
  L'application mobile n'envoie pas encore de jeton : ne pas l'activer pour une démo sur téléphone.
- **Étalonnage des dB** : placer un sonomètre (application de téléphone) près du micro, lancer `python calibrate.py`, saisir la valeur mesurée, puis recopier la ligne `CALIB_OFFSET_DB` affichée dans `noise_detect/config.py`. Mesurer le silence de la salle avec `python mic_test.py` et régler `SILENCE_DB` environ 5 dB au-dessus. À refaire si l'on change de salle.

- **Rapport PDF** : bouton « Rapport PDF » de l'onglet **Analyse IA** (ou `http://localhost:8000/api/export/pdf`).
  Il contient les chiffres clés, un tableau par personne, le graphique du temps de parole, la courbe des dB,
  le résumé IA (si une clé GROQ / GEMINI / ANTHROPIC est définie ; sinon le rapport est produit sans) et la transcription.
  `?ai=false` pour l'obtenir sans résumé IA ; `?session=seance_AAAAMMJJ_HHMMSS.json` pour une séance enregistrée.
  Pour que les phrases en arabe aient leurs lettres liées : `pip install arabic-reshaper python-bidi` (facultatif).
- **Séances enregistrées** : à chaque arrêt, la séance (statistiques et phrases) est écrite dans `sessions/seance_AAAAMMJJ_HHMMSS.json`
  (pas pour la simulation). Liste : `http://localhost:8000/api/session/saved`. Ce dossier contient des transcriptions :
  il est ignoré par Git.
- **Analyser un enregistrement** au lieu du micro : `POST /api/session/demo-wav` (depuis `http://localhost:8000/docs`) avec un fichier WAV
  (n'importe quelle fréquence, mono ou stéréo, 16 ou 24 bits). Le fichier passe par le vrai moteur ; aucune phrase n'est abandonnée,
  et la séance s'arrête et s'enregistre à la fin du fichier. Pratique comme plan B pour la démo.

## 7. Dépannage macOS

| Problème | Solution |
|---|---|
| `brew: command not found` | Installer Homebrew (commande sur [brew.sh](https://brew.sh)), puis rouvrir le Terminal. |
| `No module named streamlit` (ou fastapi, uvicorn…) | Le `.venv` n'est pas activé (`source .venv/bin/activate`), ou `pip install -r requirements.txt` s'est arrêté sur une erreur : relire la fin de son affichage. |
| `Could not find a version that satisfies the requirement vosk==0.3.45` | Ancienne version de `requirements.txt` : faire `git pull`, puis relancer `pip install -r requirements.txt`. |
| `npm error EACCES` / `Your cache folder contains root-owned files` | `sudo chown -R $(id -u):$(id -g) ~/.npm` (mot de passe de session, rien ne s'affiche pendant la saisie), puis relancer `npm install`. |
| `vite: command not found` | `npm install` n'a pas abouti dans `frontend/` : corriger l'erreur affichée, puis relancer `npm install`. |
| Le micro ne capte rien | Réglages Système → Confidentialité et sécurité → **Microphone** : autoriser le navigateur, le Terminal ou VS Code. |
| `code: command not found` | Dans VS Code : `Cmd + Shift + P` → *Shell Command: Install 'code' command in PATH*. |
| Le téléphone n'atteint pas le backend | Même Wi-Fi ; backend lancé avec `--host 0.0.0.0` ; accepter la demande « connexions entrantes » de macOS ; tester `http://<IP du Mac>:8000` dans le navigateur du téléphone. |

## 8. Mesures de performance

Les trois interfaces partagent le même moteur : la précision d'identification et de classement est donc identique. Seuls l'affichage et les fonctions disponibles diffèrent.

| Mesure | Valeur |
|---|---|
| Transcription d'une phrase (Whisper small, Mac M4) | environ 2 s ; 0,6 s de calcul par seconde d'audio |
| Mots justes, voix de synthèse (`check_transcription.py --auto`) | small : 92 % (fr 88 %, ar 100 %, en 100 %) ; base : 80 % |
| Test d'identification rapide (5 s, onglet Voix de l'équipe) | 8 sur 8 reconnues au livrable 1 |
| Délai entre la parole et l'affichage (Streamlit, web, mobile) | à mesurer lors de la répétition |
| Délai entre la parole et l'affichage (micro du téléphone) | à mesurer |

## 9. Travailler avec Git

1. Récupérer les nouveautés au début de chaque séance : `git pull origin main`.
2. Ajouter seulement les fichiers voulus (`git add chemin/du/fichier`), puis `git commit -m "feat(module): description courte"` et `git push`.
3. Chacune relit les modifications des autres avant de fusionner.
4. Ne jamais commiter : `node_modules`, `dist`, `.env.local`, une clé d'API, ni votre adresse IP personnelle dans `mobile/src/config.ts`.
5. Après un `git pull`, refaire `npm install` dans `frontend` et dans `mobile` si leurs dépendances ont changé.
---

## 10. Architecture

```mermaid
flowchart LR
  subgraph Client
    Web[React Web 5173]
    Streamlit[Streamlit 8501]
    Mobile[Expo Mobile]
  end
  subgraph Backend
    API[FastAPI 8000]
    SM[SessionManager]
    Tracker[Tracker stats]
    ASR[Whisper + SpeakerID]
    Archive[ArchiveService]
  end
  Web <-->|WebSocket / REST| API
  Mobile <-->|WebSocket / REST| API
  Streamlit -->|moteur integre| noise_detect
  API --> SM --> Tracker
  SM --> ASR
  SM -->|arret| Archive
  Archive -->|JSON| sessions[(sessions/)]
```

- **Un seul moteur** : `noise_detect` (Whisper, identification, calcul des pourcentages). Streamlit l'integre directement ; web et mobile passent par le backend FastAPI.
- **Trois interfaces** : memes resultats, memes couleurs par personne (Rajae, Houda, Ibtissam, Safaa).
- **Archives** : chaque seance arretee est ecrite en JSON dans `sessions/` et relue par l'onglet *Historique* (comparaison, tendances, conseils automatiques).

## 11. Demarrage en un clic (Docker)

```powershell
docker compose up --build
```

- Web : http://localhost:8080
- API : http://localhost:8000 (docs : /docs)
- Streamlit (optionnel) : `docker compose --profile streamlit up`

Les profils vocaux et les seances sont conserves dans des volumes nommes (`profiles`, `sessions`).

## 12. Captures

| Web (tableau de bord) | Web (historique) | Streamlit |
|---|---|---|
| ![dashboard](docs/screenshots/dashboard-web.jpg) | ![history](docs/screenshots/history-web.jpg) | ![streamlit](docs/screenshots/streamlit.jpg) |

## 13. Qualite & tests

- Backend + frontend : `python -m pytest tests backend/tests -q` (186+ tests) et `npm run build`.
- E2E (Playwright) : `cd frontend && VITE_USE_MOCK=true npm run build && npx playwright test`.
- CI GitHub : Python (Ubuntu/macOS/Windows) + build frontend + E2E.
