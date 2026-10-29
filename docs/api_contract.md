# 📜 Contrat d'API — SoundScope Backend

> **Version** : 0.1.0  
> **Base URL** : `http://localhost:8000`  
> **Frontend URL** : `http://localhost:5173`  
> **CORS** : configuré pour `SOUNDSCOPE_CORS_ORIGIN` (défaut `http://localhost:5173`)

> [!IMPORTANT]
> `getUserMedia` exige **HTTPS** en dehors de `localhost`. Pour un déploiement
> sur le réseau local, utilisez un certificat auto-signé ou un tunnel (ex. ngrok).

---

## Table des matières

1. [Format audio binaire](#1-format-audio-binaire)
2. [WebSockets](#2-websockets)
3. [Endpoints REST](#3-endpoints-rest)
4. [Modèles de données](#4-modèles-de-données)
5. [Exemples JSON complets](#5-exemples-json-complets)
6. [Codes d'erreur](#6-codes-derreur)

---

## 1. Format audio binaire

Le navigateur capture l'audio via `getUserMedia` + AudioWorklet puis envoie
des chunks binaires sur `/ws/audio`.

| Paramètre        | Valeur                  |
| ---------------- | ----------------------- |
| Encodage         | **PCM Int16 little-endian** |
| Canaux           | **1** (mono)            |
| Fréquence        | **16 000 Hz**           |
| Taille de chunk  | **~100 ms** (~1600 échantillons = 3200 octets) |
| Byte order       | Little-endian           |

```
getUserMedia({ audio: {
  autoGainControl: false,
  noiseSuppression: false,
  echoCancellation: false,
  sampleRate: 16000,
  channelCount: 1
}})
```

L'AudioWorklet rééchantillonne si nécessaire (le navigateur peut fournir 44100/48000 Hz),
convertit en Int16 LE, et envoie le buffer binaire brut au WebSocket.

---

## 2. WebSockets

### 2.1. `/ws/audio` — Audio (client → serveur)

| Direction | Contenu |
| --------- | ------- |
| Client → Serveur | Chunks binaires Int16 LE, mono, 16 kHz |
| Serveur → Client | **Rien** (unidirectionnel) |

Le serveur accumule les chunks, les découpe en phrases (segmenter), puis les
envoie au pipeline de traitement. Si la file est pleine, le segment le plus
ancien est abandonné (`dropped` s'incrémente).

**Reconnexion automatique côté client** : si la connexion se ferme, le client
attend 1 s puis retente (backoff exponentiel jusqu'à 30 s).

### 2.2. `/ws/dashboard` — Dashboard (serveur → client)

| Direction | Contenu |
| --------- | ------- |
| Serveur → Client | Messages JSON typés (voir ci-dessous) |
| Client → Serveur | **Rien** (unidirectionnel) |

À la connexion, le serveur envoie immédiatement un message `snapshot` avec
l'état complet. Ensuite, il pousse des messages au fil de l'eau.

#### Types de messages

| `type`      | Quand | Contenu (`data` / champs) |
| ----------- | ----- | ------------------------- |
| `utterance` | Chaque phrase analysée | `Utterance` |
| `snapshot`  | À la connexion + toutes les 5 s si actif | `SessionSnapshot` |
| `status`    | Changement d'état | `{ status, message }` |
| `error`     | Erreur du pipeline | `{ message, detail }` |

> [!NOTE]
> Le niveau dB **live** affiché sur la jauge est calculé côté navigateur
> (instantané sur le buffer audio). Le dB de chaque `Utterance` fait foi côté
> serveur (calculé sur le segment complet).

---

## 3. Endpoints REST

### 3.1. Configuration

#### `GET /api/config`
Retourne la configuration courante.

**Réponse** `200` :
```json
{
  "app_name": "SoundScope",
  "silence_db": 43.0,
  "max_db": 120.0,
  "whisper_model": "base",
  "speaker_backend": "resemblyzer",
  "languages": ["fr", "ar", "en"],
  "speakers": ["Rajae", "Houda", "Ibtissam", "Safaa"],
  "topic_filter": true,
  "use_lexicon": true,
  "calib_offset_db": 90.0
}
```

#### `PATCH /api/config`
Modifie un ou plusieurs réglages.

**Requête** :
```json
{
  "topic_text": "relais, transistor, ESP32",
  "anchors": ["Rajae"],
  "use_lexicon": false
}
```

**Réponse** `200` :
```json
{ "ok": true, "message": "Configuration mise à jour" }
```

---

### 3.2. Session

#### `POST /api/session/start`
Démarre une session d'écoute.

**Requête** :
```json
{ "mode": "mic" }
```
ou pour le mode démo :
```json
{ "mode": "demo" }
```

**Réponse** `200` :
```json
{ "ok": true, "message": "Session démarrée en mode mic" }
```

#### `POST /api/session/stop`
Arrête la session en cours.

**Réponse** `200` :
```json
{ "ok": true, "message": "Session arrêtée" }
```

#### `GET /api/session/snapshot`
Retourne le snapshot courant de la session.

**Réponse** `200` : → `SessionSnapshot` (voir §4)

#### `GET /api/session/history`
Retourne l'historique complet des phrases.

**Réponse** `200` :
```json
{
  "history": [ /* liste d'Utterance */ ],
  "total": 42
}
```

---

### 3.3. Locuteurs (Speakers)

#### `GET /api/speakers`
Liste des personnes avec leur profil.

**Réponse** `200` :
```json
[
  {
    "name": "Rajae",
    "enrolled": true,
    "backend": "gmm",
    "enrolled_at": "2026-10-15T14:30:00Z",
    "quality": "Excellente",
    "frames": 1450
  },
  {
    "name": "Houda",
    "enrolled": false,
    "backend": null,
    "enrolled_at": null,
    "quality": "",
    "frames": null
  }
]
```

#### `POST /api/speakers`
Ajoute une personne.

**Requête** :
```json
{ "name": "Amina" }
```

**Réponse** `201` :
```json
{ "ok": true, "message": "Amina ajoutée" }
```

**Erreurs** :
- `400` : nom invalide ou déjà existant
- `422` : corps de requête invalide

#### `DELETE /api/speakers/{name}`
Supprime une personne et son profil.

**Réponse** `200` :
```json
{ "ok": true, "message": "Rajae supprimée" }
```

#### `POST /api/speakers/{name}/enroll`
Enregistre le profil vocal à partir d'un fichier WAV.

**Requête** : `multipart/form-data`
- `file` : fichier WAV (mono, 16 kHz recommandé)

**Réponse** `200` :
```json
{
  "name": "Rajae",
  "db": 62.5,
  "frames": 1200,
  "quality": "Excellente",
  "engine": "gmm",
  "warnings": []
}
```

#### `GET /api/speakers/{name}/profile`
Information sur le profil vocal d'une personne.

**Réponse** `200` :
```json
{
  "name": "Rajae",
  "enrolled": true,
  "backend": "gmm",
  "enrolled_at": "2026-10-15T14:30:00Z",
  "quality": "Excellente",
  "frames": 1450
}
```

#### `POST /api/speakers/quick-test`
Test rapide « Qui parle ? » à partir d'un fichier WAV.

**Requête** : `multipart/form-data`
- `file` : fichier WAV (~4 s de voix)

**Réponse** `200` :
```json
{
  "who": "Rajae",
  "scores": { "Rajae": 3.45, "Houda": -1.2, "Ibtissam": 0.8, "Safaa": -0.5 },
  "noise": false,
  "threshold": 1.5,
  "db": 65.3
}
```

---

### 3.4. Export

#### `GET /api/export/csv`
Télécharge le rapport de la session au format CSV.

**Réponse** `200` : `text/csv; charset=utf-8-sig`  
Fichier : `rapport_seance.csv`

#### `GET /api/export/markdown`
Télécharge le résumé au format Markdown.

**Réponse** `200` : `text/markdown; charset=utf-8`  
Fichier : `resume_seance.md`

---

### 3.5. Analyse IA

#### `GET /api/insights`
Analyse hors ligne de la séance (sujet, mots-clés, ambiance…).

**Réponse** `200` : → `InsightsResult` (voir §4)

#### `POST /api/llm/summarize`
Génère un résumé rédigé par un modèle de langage.

**Requête** :
```json
{ "provider": "groq" }
```
(`provider` optionnel : `"groq"`, `"gemini"`, `"anthropic"` ou `null` pour auto)

**Réponse** `200` :
```json
{
  "text": "## Résumé de la séance\n\nLa séance a porté sur…",
  "model": "llama-3.3-70b-versatile",
  "provider": "groq"
}
```

**Erreurs** :
- `503` : aucune clé API configurée
- `502` : le fournisseur a retourné une erreur

---

## 4. Modèles de données

### `Utterance`
```typescript
interface Utterance {
  id: string;                    // UUID court
  timestamp: number;             // UNIX epoch (secondes)
  speaker: string;               // nom ou "Inconnu"
  db_level: number;              // 0–120 dB
  duration_s: number;            // durée en secondes
  transcript: string;            // texte transcrit
  label: "information" | "bavardage" | "bruit" | "cri";
  language: string;              // "fr", "ar", "en", "?"
  note: string;                  // termes trouvés
}
```

### `SpeakerStats`
```typescript
interface SpeakerStats {
  name: string;
  n_utterances: number;
  avg_db: number;
  info_pct: number;              // % par phrases
  noise_pct: number;             // % par phrases
  total_duration_s: number;
  info_duration_pct: number;     // % par durée
  noise_duration_pct: number;    // % par durée
}
```

### `SessionSnapshot`
```typescript
interface SessionSnapshot {
  status: "idle" | "loading" | "running" | "stopped" | "error";
  mode: "mic" | "demo" | null;
  speakers: Record<string, SpeakerStats>;
  dropped: number;
  history: Utterance[];
}
```

### Messages WebSocket
```typescript
type WsDashboardMessage =
  | { type: "utterance"; data: Utterance }
  | { type: "snapshot"; data: SessionSnapshot }
  | { type: "status"; status: SessionStatus; message: string }
  | { type: "error"; message: string; detail: string };
```

---

## 5. Exemples JSON complets

### Message `utterance`
```json
{
  "type": "utterance",
  "data": {
    "id": "a1b2c3d4",
    "timestamp": 1698523456.789,
    "speaker": "Rajae",
    "db_level": 62.3,
    "duration_s": 3.2,
    "transcript": "Le relais permet de commander une lampe avec l'ESP32",
    "label": "information",
    "language": "fr",
    "note": "relais, esp32"
  }
}
```

### Message `snapshot`
```json
{
  "type": "snapshot",
  "data": {
    "status": "running",
    "mode": "mic",
    "speakers": {
      "Rajae": {
        "name": "Rajae",
        "n_utterances": 12,
        "avg_db": 62.3,
        "info_pct": 75.0,
        "noise_pct": 25.0,
        "total_duration_s": 38.4,
        "info_duration_pct": 78.0,
        "noise_duration_pct": 22.0
      },
      "Houda": {
        "name": "Houda",
        "n_utterances": 8,
        "avg_db": 55.1,
        "info_pct": 60.0,
        "noise_pct": 40.0,
        "total_duration_s": 24.0,
        "info_duration_pct": 65.0,
        "noise_duration_pct": 35.0
      }
    },
    "dropped": 0,
    "history": []
  }
}
```

### Message `status`
```json
{
  "type": "status",
  "status": "running",
  "message": "Écoute en cours · voix : gmm · Whisper base"
}
```

### Message `error`
```json
{
  "type": "error",
  "message": "Erreur du pipeline",
  "detail": "RuntimeError : failed to allocate memory"
}
```

---

## 6. Codes d'erreur

| Code | Signification |
| ---- | ------------- |
| `200` | Succès |
| `201` | Ressource créée (POST speakers) |
| `400` | Requête invalide (nom existant, données manquantes) |
| `404` | Ressource introuvable (speaker inconnu) |
| `409` | Conflit (session déjà en cours) |
| `422` | Corps de requête invalide (validation Pydantic) |
| `502` | Erreur du fournisseur LLM |
| `503` | Service indisponible (pas de clé API, modèle non chargé) |

