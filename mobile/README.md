# SoundScope Mobile (React Native, Expo)

Application mobile qui affiche, depuis le backend FastAPI, les niveaux par personne
(dB, % information, % bruit), les dernières phrases et l'état des voix de l'équipe.

## Installation
1. Crée le projet Expo (une seule fois) :
   `npx create-expo-app@latest soundscope-mobile --template blank-typescript`
2. Copie `App.tsx` et le dossier `src/` de ce zip dans ce projet (remplace `App.tsx`).
3. Dans `src/config.ts`, mets l'adresse IPv4 de ton PC (`ipconfig`), par exemple `http://192.168.1.103:8000`.

## Backend (sur le PC)
- Arrête le service qui occupe le port 8000 (`Stop-Service PBFManager`, PowerShell admin).
- Lance : `python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000`
- Autorise le port (PowerShell admin) :
  `New-NetFirewallRule -DisplayName "SoundScope 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow`
- Test : `http://192.168.1.103:8000/` dans le navigateur du téléphone doit afficher `"app":"SoundScope"`.

## Lancement
`npx expo start`, puis scanne le QR code avec Expo Go (même Wi-Fi que le PC).

## Non inclus
Micro du téléphone et sous-titres en direct (voir le plan : bonus après la démonstration).
