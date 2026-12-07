# Démo du 21/12 — guide de répétition

Objectif : montrer en direct la chaîne complète — **micro (téléphone ou PC) → backend → identification des voix → transcription → étiquetage information / bruit → tableau de bord web et mobile**.

Durée conseillée : 6 à 8 minutes.

## 1. Matériel et réseau

- Le PC de démonstration (Windows) avec le projet installé (`.venv`).
- Le téléphone Android avec l'APK **SoundScope** installé (voir README §4).
- Le téléphone et le PC sur **le même Wi-Fi** (ou sur le même réseau Tailscale).
- Un micro sur le PC (interne ou casque) pour le plan B « micro du navigateur ».

> L'APK de démonstration contient l'adresse `http://100.79.104.239:8000`. Si la démo tourne sur un autre PC,
> recompiler l'APK avec la nouvelle adresse (profil `preview` de `mobile/eas.json`) ou utiliser le micro du
> navigateur sur le web.

## 2. La veille (J-1)

- [ ] **Réenregistrer les 4 voix** sur le PC de démo, le même jour, à 50 cm du micro :
      web `http://localhost:5173` → onglet **Voix de l'équipe** → 25 s par personne.
      (Les profils actuels datent du 18–19/10 : l'identification est moins fiable.)
- [ ] Vérifier le micro du PC :
      ```powershell
      .\.venv\Scripts\python.exe mic_test.py
      ```
      Les niveaux doivent bouger entre ~50 et ~70 dB quand quelqu'un parle.
- [ ] Ajuster le seuil d'identification (onglet **Évaluation**, protocole C1–C9) → `profiles/threshold.json`.
- [ ] Installer l'APK sur le téléphone et faire **une session complète** de test.
- [ ] Préparer le plan B : **vidéo d'écran de 5 min** + APK sur clé USB.

## 3. Lancement (ordre exact)

**Terminal 1 — backend accessible depuis le téléphone**
```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
Attendre `http://localhost:8000/health` → `"models": "ready"` (1 à 3 min la première fois).

**Terminal 2 — tableau de bord web**
```powershell
cd frontend
npm run dev
```
→ `http://localhost:5173`

**Terminal 3 — interface Streamlit (optionnelle)**
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
→ `http://localhost:8501`

**Téléphone** : ouvrir **SoundScope** → onglet **« Micro du téléphone »** → **« Démarrer avec le micro »** → autoriser le micro.

## 4. Déroulé de la démo

1. Ouvrir le dashboard web, montrer l'état **« En attente »** (aucune donnée simulée).
2. Chacun parle à son tour (Rajae, Houda, Ibtissam, Safaa) : les prénoms doivent s'afficher.
3. Une phrase en **français**, puis une en **anglais** : la transcription suit.
4. Un bruit court (clés, applaudissement) : étiquette **bruit** au lieu de **bavardage**.
5. Laisser 3 s de silence : la phrase se ferme et s'ajoute à l'historique.
6. Montrer le **téléphone en direct** : même session, mêmes phrases que le web.
7. **Arrêter l'écoute** : la séance est enregistrée dans `sessions/` (fichiers JSON).
8. Montrer l'historique et exporter le rapport : `http://localhost:8000/api/export/pdf` (ou CSV / Markdown).

## 5. Plan B (si le micro lâche)

| Solution | Comment |
|---|---|
| Micro du navigateur | Sur le web 5173, cliquer « Démarrer » et autoriser le micro |
| Fichier WAV | `POST /api/session/demo-wav` depuis `http://localhost:8000/docs` |
| Séance déjà enregistrée | `GET /api/session/saved` puis rejouer/analyser une séance de `sessions/` |
| Mode simulation | Onglet « Simulation » : fausses phrases, uniquement pour l'affichage |
| Vidéo de secours | Lancer la vidéo préparée |

## 6. Dépannage rapide

| Symptôme | Cause probable | Solution |
|---|---|---|
| « Backend injoignable » sur le téléphone | IP différente, Wi-Fi différent, pare-feu | tester `http://<ip>:8000/` dans le navigateur du téléphone ; autoriser le port 8000 |
| Le téléphone demande Expo Go | mauvais APK / ancienne version | réinstaller `SoundScope-1.0.0-mic.apk` |
| 0 phrase alors que ça parle | onglet « Simulation » ou micro refusé | onglet « Micro du téléphone », vérifier la permission Android |
| Prénoms faux ou « Inconnu » | profils anciens / autre pièce | réenregistrer les 4 voix, ajuster le seuil |
| Transcription lente au début | Whisper n'est pas encore chargé | attendre `"models": "ready"` avant de démarrer |

## 7. Après la démo

- Vérifier la séance sauvegardée : `sessions/seance_*.json` (mode `mic` uniquement).
- Exporter : `/api/export/pdf`, `/api/export/csv`, `/api/export/markdown`.
- Garder l'APK de secours : release GitHub `apk-mic-2026-12-07` (le lien EAS expire le 21/12/2026).
