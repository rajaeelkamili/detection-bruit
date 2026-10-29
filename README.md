# SoundScope — Système Intelligent de Détection & Analyse Acoustique (IoT – Pr. Bousmah)

**Équipe :** Rajae, Houda, Ibtissam, Safaa.  
**Objectif :** Analyse du climat acoustique de la salle en temps réel. Pour chaque personne : niveau sonore (dB SPL), répartition parole / information, bavardage, bruit et cris, transcription et synthèses IA.

---

## 🚀 Guide de Démarrage Rapide (Pour l'équipe)

Le projet est divisé en deux parties complémentaires :
1. **Le Backend** (Python 3.12 / FastAPI) : traite le flux audio, calcule les niveaux dB, applique le VAD, Whisper et les profils vocaux.
2. **Le Frontend** (React 18 / TypeScript / Vite / Three.js) : tableau de bord moderne avec l'orbe 3D, les graphiques temps réel et les rapports IA.

---

### Étape 0 : Prérequis indispensables sur votre PC

1. **Python 3.12** (obligatoire, Python 3.14 n'est pas encore compatible avec certaines bibliothèques audio) :
   ```powershell
   winget install Python.Python.3.12
   ```
2. **Node.js (v18 ou supérieur)** :
   Vérifiez avec `node -v`. Si ce n'est pas installé : téléchargez la version LTS sur [nodejs.org](https://nodejs.org/).
3. **Autoriser les scripts PowerShell** (à faire une seule fois si l'activation échoue) :
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   ```

---

### Étape 1 : Cloner le dépôt et récupérer les fichiers

Ouvrez un terminal **PowerShell** dans votre dossier de travail :
```powershell
git clone https://github.com/rajaeelkamili/detection-bruit.git
cd detection-bruit
```

---

### Étape 2 : Lancer le Backend (Terminal 1)

Dans votre premier terminal PowerShell à la racine du projet `detection-bruit` :

1. **Créer et activer l'environnement virtuel Python** :
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Installer les dépendances** :
   ```powershell
   pip install webrtcvad-wheels
   pip install resemblyzer --no-deps
   pip install numpy scipy librosa torch sounddevice faster-whisper pytest pytest-asyncio httpx fastapi "uvicorn[standard]" websockets pydantic pandas
   ```
   > ⚠️ **Important :** N'exécutez pas un simple `pip install -r requirements.txt` brut, car `webrtcvad` sans wheels requiert un compilateur Visual Studio C++.

3. **Lancer le serveur Backend FastAPI** :
   ```powershell
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```
   ✅ Le backend est prêt lorsqu'il affiche :  
   `Uvicorn running on http://0.0.0.0:8000`  
   Documentation interactive disponible sur : `http://localhost:8000/docs`

---

### Étape 3 : Lancer l'Interface Web Frontend (Terminal 2)

Ouvrez un **deuxième terminal PowerShell** et rendez-vous dans le dossier `frontend` :

1. **Naviguer dans le dossier frontend** :
   ```powershell
   cd detection-bruit\frontend
   ```

2. **Installer les packages npm** (à faire la première fois) :
   ```powershell
   npm install
   ```

3. **Démarrer l'application Vite** :
   ```powershell
   npm run dev
   ```
   ✅ Le frontend démarre en quelques secondes sur :  
   👉 **`http://localhost:5173`** (ouvre automatiquement dans votre navigateur).

---

## 🎙️ Comment tester et utiliser l'application

Une fois sur `http://localhost:5173` :

1. **Option A — Mode Démo / Simulation (sans micro requis)** :
   - Cliquez sur le bouton de lecture **Démarrer** dans la barre de contrôle supérieure.
   - Les données acoustiques, la sphère 3D, les niveaux dB et les locuteurs s'animent automatiquement grâce à la simulation interne.

2. **Option B — En direct avec votre Micro** :
   - Assurez-vous que le backend tourne sur le port `8000`.
   - Autorisez l'accès au microphone dans la notification de votre navigateur.
   - Parlez à voix haute : le niveau dB en temps réel fait pulser l'orbe 3D, transcrit vos phrases et alimente les indicateurs de bavardage et d'information.

3. **Les 3 écrans disponibles dans le menu de gauche** :
   - 🔴 **Direct** : Climat de la salle, orbe 3D Fresnel, niveau dB instantané, courbe temporelle et analyse par locuteur.
   - 👥 **Voix de l'équipe** : Temps de parole individuel, profils vocaux (Rajae, Houda, Ibtissam, Safaa) et transcription des interventions.
   - 🧠 **Analyse IA** : Synthèse automatique, métriques de concentration, dynamique d'échange et export du rapport de séance.

---

## 🧪 Vérification des Tests Automatisés

Pour s'assurer que tout fonctionne sans anomalie :

- **Tester le backend** (dans le Terminal 1 avec `.venv` activé) :
  ```powershell
  python -m pytest tests
  # Doit afficher : 10 passed
  ```
- **Tester la compilation du frontend** (dans le dossier `frontend`) :
  ```powershell
  npm run build
  # Doit valider tsc --noEmit et vite build sans erreur
  ```

---

## 👥 Travailler avec Git (Règles pour l'équipe)

Chaque membre doit travailler sur sa propre branche pour éviter d'écraser le travail des autres :

1. **Créer votre branche personnelle** (première fois) :
   ```powershell
   git checkout -b prenom        # ex: git checkout -b houda
   ```

2. **À chaque début de séance** :
   ```powershell
   git pull origin main          # Récupérer les dernières nouveautés
   ```

3. **Pour envoyer vos modifications** :
   ```powershell
   git add .
   git commit -m "feat(module): description courte de ce qui a changé"
   git push -u origin prenom     # Première fois
   git push                      # Les fois suivantes
   ```

4. Rendez-vous ensuite sur GitHub pour ouvrir une **Pull Request** vers la branche `main`.  
   *Demandez à une camarade de relire et valider avant de fusionner !*

---

## 🔊 Étalonnage & Enregistrement des Empreintes Vocales

Pour enregistrer la voix de chaque membre sur le PC de démonstration :

```powershell
# Enregistrer 10 secondes de voix pour chaque personne :
python -m noise_detect.enroll Rajae
python -m noise_detect.enroll Houda
python -m noise_detect.enroll Ibtissam
python -m noise_detect.enroll Safaa
```

Pour étalonner les décibels par rapport à la salle :
1. Lancez `python calibrate.py` avec une application sonomètre sur smartphone à côté du micro.
2. Renseignez la valeur mesurée pour aligner l'offset dans `noise_detect/config.py`.

---

## 🛠️ Dépannage & FAQ

- **Erreur `Set-ExecutionPolicy` lors de l'activation de `.venv`** :  
  Tapez `Set-ExecutionPolicy -Scope Process Bypass` dans PowerShell, puis relancez `.\.venv\Scripts\Activate.ps1`.
- **Le micro n'est pas détecté dans le navigateur** :  
  Vérifiez les permissions du navigateur (icône cadenas à gauche de `http://localhost:5173`) et assurez-vous d'avoir cliqué sur « Autoriser le micro ».
- **Le Frontend n'arrive pas à contacter le Backend** :  
  Vérifiez que le terminal Backend tourne bien sur `http://localhost:8000` et qu'aucune autre application n'utilise déjà ce port.
- **Whisper télécharge des fichiers au premier démarrage** :  
  C'est normal, le modèle vocal s'initialise lors de la première utilisation (nécessite une connexion Internet de quelques minutes).
