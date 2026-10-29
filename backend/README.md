# ⚙️ SoundScope Backend (FastAPI)

Backend FastAPI pour le traitement audio temps réel, la transcription Whisper, l'identification du locuteur et la diffusion WebSocket vers le tableau de bord React.

## 🚀 Installation & Lancement rapide

### 1. Prérequis & Environnement virtuel
```powershell
cd detection-bruit

# Si l'environnement virtuel n'est pas encore créé :
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Installation des dépendances backend :
pip install -r backend/requirements.txt
```

### 2. Démarrage du serveur FastAPI
Depuis le dossier `detection-bruit` :
```powershell
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --host 0.0.0.0 --port 8000
```
- **Documentation Swagger interactive** : [http://localhost:8000/docs](http://localhost:8000/docs)
- **Documentation Redoc** : [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🔒 Configuration Réseau, CORS & HTTPS

1. **CORS** : Par défaut, `http://localhost:5173` et `http://127.0.0.1:5173` sont autorisés.
   Pour spécifier une autre origine (ex. en production ou réseau local) :
   ```powershell
   $env:SOUNDSCOPE_CORS_ORIGIN = "https://mon-domaine.lan"
   ```
2. **Exigence HTTPS pour le micro du navigateur (`getUserMedia`)** :
   Les navigateurs modernes n'autorisent l'accès au microphone que sur `localhost` / `127.0.0.1` ou via **HTTPS**.
   Si vous testez depuis un autre appareil sur le réseau local (ex: tablette, smartphone), servez l'application en HTTPS ou utilisez un tunnel sécurisé.

---

## 🧪 Exécution des tests pytest

```powershell
.\.venv\Scripts\pytest.exe backend/tests -v
```

Les 10 tests automatisés couvrent :
- Endpoints REST : `/`, `/api/config`, `/api/speakers`, `/api/session`, `/api/export`, `/api/insights`
- WebSockets : `/ws/dashboard` (push initial du snapshot), `/ws/audio` (streaming binaire PCM Int16)
- File bornée anti-retard : abandon des plus anciens segments et incrément de `dropped` sous charge
- Mode démo : upload et traitement d'un fichier WAV sans microphone

