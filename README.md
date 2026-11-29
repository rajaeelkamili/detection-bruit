# SoundScope — Détection et analyse acoustique (IoT, Pr. Bousmah)

**Équipe :** Rajae, Houda, Ibtissam, Safaa.
**Objectif :** analyser le climat acoustique de la salle en temps réel. Pour chaque personne : niveau sonore (dB), part d'information, de bavardage et de bruit, transcription et synthèse IA.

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

Les sous-titres en direct demandent `LIVE_CAPTIONS=1` avec le micro (voir la section 6). En simulation, ils s'affichent sans réglage.

---

## 1. Prérequis (Windows)

1. **Python 3.12** (3.14 n'est pas encore compatible avec certaines bibliothèques audio) :
   ```powershell
   winget install Python.Python.3.12
   ```
2. **Node.js 18 ou plus** pour le web et le mobile (`node -v`). Sinon : version LTS sur [nodejs.org](https://nodejs.org/).
3. **Autoriser les scripts PowerShell**, si l'activation de `.venv` échoue :
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   ```

## 2. Installer le projet (une seule commande)

   ```powershell
   git clone https://github.com/rajaeelkamili/detection-bruit.git
   cd detection-bruit
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

Le script crée le `.venv` (Python 3.12), installe les bibliothèques Python et npm (web et mobile),
copie les voix de l'équipe dans `profiles/` et crée `mobile/.env.local` avec l'adresse IP du PC.
Il ne lance rien : voir la section 4.

## 3. Voix de l'équipe

Les profils vocaux (`profiles/*.npz`) ne sont **pas** dans Git. Le dossier `profils_equipe/` en contient une copie : sur un nouveau PC, avant le premier lancement :

```powershell
Copy-Item profils_equipe\* profiles\
```

Les scores sont plus fiables avec des profils enregistrés sur le PC de la démonstration. Pour réenregistrer (15 s par défaut) :

```powershell
python -m noise_detect.enroll Rajae
python -m noise_detect.enroll Houda
python -m noise_detect.enroll Ibtissam
python -m noise_detect.enroll Safaa
```

Les profils sont des données personnelles : gardez le dépôt privé.

Le seuil d'identification réglé depuis l'onglet « Voix de l'équipe » est enregistré dans
`profiles/threshold.json`. Ce fichier n'est pas dans Git : après un réglage sur le PC de la démo,
copiez-le dans `profils_equipe/` (ou sur chaque PC) pour que tout le monde profite du même seuil.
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

**Terminal 2** :
```powershell
cd frontend
npm install
npm run dev
```
Ouvrir `http://localhost:5173`. Écrans : **Direct**, **Voix de l'équipe**, **Analyse IA**. Cliquer sur « Démarrer » : en simulation il n'y a rien à régler ; avec le micro, autoriser le micro dans le navigateur (le premier lancement charge Whisper, ce qui peut prendre plusieurs minutes).

### Mobile (React Native, Expo)
1. Sur le PC, lancer le backend en écoute sur le réseau et autoriser le port (PowerShell administrateur) :
   ```powershell
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   New-NetFirewallRule -DisplayName "SoundScope 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
   ```
2. Relever l'adresse IPv4 du PC (`ipconfig`) et la mettre dans `mobile/src/config.ts` (par exemple `http://192.168.1.103:8000`). **Chaque personne y met sa propre adresse, sans la commiter.**
3. Le téléphone et le PC sont sur le même Wi-Fi. Test : `http://<adresse>:8000/` dans le navigateur du téléphone.
4. Le micro du téléphone demande une application de développement : Expo Go ne suffit pas.
   Une personne (Rajae) la construit une fois dans le cloud avec EAS :
   cd mobile
   npm install
   npx eas-cli@latest login
   npx eas-cli@latest build --profile development --platform android
   Installer ensuite l'APK téléchargé sur le téléphone Android (« Installer quand même » dans Play Protect).
5. Lancer l'application : `npx expo start --dev-client`, ouvrir l'application SoundScope (pas Expo Go) sur le téléphone et scanner le QR code.
6. Dans l'application, choisir « Micro du téléphone » puis « Démarrer avec le micro ».

> iPhone : l'application avec micro demande un build Android (EAS). Sur iPhone, utiliser Expo Go (`npx expo start --go`) : affichage seulement, sans micro du téléphone.

## 5. Tests

```powershell
python -m pytest tests            # moteur noise_detect et interface Streamlit
python -m pytest backend/tests    # backend FastAPI
cd frontend; npm run build        # compilation TypeScript du web
```
Tout doit passer.

## 6. Réglages

- **Sous-titres en direct** : le texte s'affiche mot après mot avec Vosk (français), puis la phrase finale de Whisper le remplace.
  Le modèle (`models/vosk-model-small-fr-0.22`) est téléchargé par `setup.ps1`. Sans lui, le texte provisoire vient de Whisper
  (activer avec `$env:LIVE_CAPTIONS = "1"`, avec 2 à 4 secondes de retard).
  ```powershell
  $env:LIVE_CAPTIONS = "1"
  ```
- **Résumé IA** : une clé gratuite suffit, à définir dans la même fenêtre PowerShell avant le lancement. Ne jamais la mettre dans un fichier du projet.
  ```powershell
  $env:GROQ_API_KEY = "..."      # ou GEMINI_API_KEY, ou ANTHROPIC_API_KEY
  ```
- **Étalonnage des dB** : placer un sonomètre (application de téléphone) près du micro, lancer `python calibrate.py`, saisir la valeur mesurée, puis recopier la ligne `CALIB_OFFSET_DB` affichée dans `noise_detect/config.py`. Mesurer le silence de la salle avec `python mic_test.py` et régler `SILENCE_DB` environ 5 dB au-dessus. À refaire si l'on change de salle.

## 7. Mesures de performance

Les trois interfaces partagent le même moteur : la précision d'identification et de classement est donc identique. Seuls l'affichage et les fonctions disponibles diffèrent.

| Mesure | Valeur |
|---|---|
| Transcription d'une phrase (Whisper base) | environ 1,5 s |
| Test d'identification rapide (5 s, onglet Voix de l'équipe) | 8 sur 8 reconnues au livrable 1 |
| Délai entre la parole et l'affichage (Streamlit, web, mobile) | à mesurer lors de la répétition |
| Délai entre la parole et l'affichage (micro du téléphone) | à mesurer |

## 8. Travailler avec Git

1. Récupérer les nouveautés au début de chaque séance : `git pull origin main`.
2. Ajouter seulement les fichiers voulus (`git add chemin/du/fichier`), puis `git commit -m "feat(module): description courte"` et `git push`.
3. Chacune relit les modifications des autres avant de fusionner.
4. Ne jamais commiter : `node_modules`, `dist`, `.env.local`, une clé d'API, ni votre adresse IP personnelle dans `mobile/src/config.ts`.
5. Après un `git pull`, refaire `npm install` dans `frontend` et dans `mobile` si leurs dépendances ont changé.
