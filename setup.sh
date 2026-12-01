#!/usr/bin/env bash
# setup.sh - installe tout le projet sur macOS ou Linux (équivalent de setup.ps1 pour Windows).
# À lancer une seule fois, depuis le dossier du projet :   bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"

bleu() { printf "\033[36m%s\033[0m\n" "$*"; }
vert() { printf "\033[32m%s\033[0m\n" "$*"; }
erreur() { printf "\033[31m%s\033[0m\n" "$*" >&2; exit 1; }

# --- 1/5 Python 3.12 -----------------------------------------------------------
bleu "1/5 Environnement Python 3.12..."
PY=""
for cand in python3.12 /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12; do
  if command -v "$cand" >/dev/null 2>&1; then PY="$cand"; break; fi
done
if [ -z "$PY" ]; then
  if [ "$(uname)" = "Darwin" ]; then
    erreur "Python 3.12 est requis : brew install python@3.12   (Homebrew : https://brew.sh)"
  else
    erreur "Python 3.12 est requis (ex. sudo apt install python3.12 python3.12-venv)"
  fi
fi
[ -d .venv ] || "$PY" -m venv .venv
VPY=".venv/bin/python"

# --- 2/5 Bibliothèques Python ----------------------------------------------------
bleu "2/5 Bibliothèques Python (quelques minutes, torch est lourd)..."
"$VPY" -m pip install --upgrade pip
"$VPY" -m pip install -r requirements.txt || erreur "Installation des bibliothèques Python impossible"
if [ "$(uname)" = "Darwin" ] && ! command -v ffmpeg >/dev/null 2>&1; then
  echo "    Conseil : brew install ffmpeg (utile pour lire d'autres formats audio)."
fi

bleu "Modèle de reconnaissance en continu (Vosk, ~40 Mo)..."
if [ ! -d models/vosk-model-small-fr-0.22 ]; then
  mkdir -p models
  if curl -fL --retry 2 -o models/vosk-fr.zip \
      https://huggingface.co/rhasspy/vosk-models/resolve/main/fr/vosk-model-small-fr-0.22.zip; then
    unzip -q models/vosk-fr.zip -d models && rm -f models/vosk-fr.zip
  else
    echo "    Téléchargement impossible : les sous-titres utiliseront Whisper (rien d'autre à faire)."
  fi
else
  echo "    Modèle déjà présent."
fi

# --- 3/5 Voix de l'équipe --------------------------------------------------------
bleu "3/5 Voix de l'équipe..."
mkdir -p profiles
if ! ls profiles/*.npz >/dev/null 2>&1; then
  cp -n profils_equipe/* profiles/ 2>/dev/null || true
  echo "    Profils copiés depuis profils_equipe."
else
  echo "    Profils déjà présents."
fi

# --- 4/5 Web et mobile -----------------------------------------------------------
bleu "4/5 Web et mobile (npm)..."
command -v npm >/dev/null 2>&1 || erreur "Node.js 18 ou plus est requis : brew install node   (ou https://nodejs.org)"
if [ -d "$HOME/.npm" ] && [ -n "$(find "$HOME/.npm" ! -user "$(id -u)" -print -quit 2>/dev/null)" ]; then
  echo "    Le cache npm contient des fichiers de « root » (erreur EACCES). Corrigez avec :"
  echo "      sudo chown -R $(id -u):$(id -g) \"$HOME/.npm\""
  exit 1
fi
(cd frontend && npm install) || erreur "npm install impossible dans frontend"
(cd mobile && npm install) || erreur "npm install impossible dans mobile"

# --- 5/5 Adresse du backend pour le téléphone ------------------------------------
bleu "5/5 Adresse du backend pour le téléphone..."
if [ ! -f mobile/.env.local ]; then
  IP=""
  if [ "$(uname)" = "Darwin" ]; then
    IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)"
  else
    IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
  fi
  if [ -n "$IP" ]; then
    echo "EXPO_PUBLIC_API_URL=http://${IP}:8000" > mobile/.env.local
    echo "    mobile/.env.local créé avec http://${IP}:8000"
  else
    cp mobile/.env.example mobile/.env.local
    echo "    Adresse non trouvée : mettez l'IP du Mac dans mobile/.env.local (ipconfig getifaddr en0)."
  fi
else
  echo "    mobile/.env.local existe déjà."
fi

echo
vert "Installation terminée."
echo "Backend  :  source .venv/bin/activate && python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000"
echo "Web      :  cd frontend && npm run dev     puis http://localhost:5173"
echo "Streamlit:  source .venv/bin/activate && python -m streamlit run app.py"
