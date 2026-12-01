/**
 * Types de données principaux — correspondance 1:1 avec backend/models/schemas.py
 *
 * Conventions :
 * - Les noms de champs suivent le snake_case du backend (cohérence JSON).
 * - Les énumérations sont des unions littérales de chaînes.
 */

// ---------------------------------------------------------------------------
//  Énumérations
// ---------------------------------------------------------------------------

/** Catégorie d'une phrase analysée */
export type UtteranceLabel = "information" | "bavardage" | "bruit" | "cri";

/** État de la session */
export type SessionStatus = "idle" | "loading" | "running" | "stopped" | "error";

/** Source audio */
export type SessionMode = "mic" | "demo" | "file";

/** Moteur d'identification vocale */
export type SpeakerBackend = "resemblyzer" | "gmm";

// ---------------------------------------------------------------------------
//  Utterance
// ---------------------------------------------------------------------------

/** Résultat d'analyse d'un segment audio (une « phrase »). */
export interface Utterance {
  id: string;
  timestamp: number;
  speaker: string;
  db_level: number;
  duration_s: number;
  transcript: string;
  label: UtteranceLabel;
  language: string;
  note: string;
}

// ---------------------------------------------------------------------------
//  Locuteurs
// ---------------------------------------------------------------------------

/** Profil vocal d'une personne. */
export interface SpeakerProfile {
  name: string;
  enrolled: boolean;
  backend: SpeakerBackend | null;
  enrolled_at: string | null; // ISO 8601
  quality: string;
  frames: number | null;
}

/** Statistiques cumulées d'un locuteur pendant la session. */
export interface SpeakerStats {
  name: string;
  n_utterances: number;
  avg_db: number;
  info_pct: number;
  noise_pct: number;
  total_duration_s: number;
  info_duration_pct: number;
  noise_duration_pct: number;
}

/** Résultat de l'enrôlement vocal. */
export interface EnrollResult {
  name: string;
  db: number;
  frames: number | null;
  quality: string;
  engine: string;
  warnings: string[];
}

/** Résultat du test rapide « Qui parle ? ». */
export interface QuickTestResult {
  who: string;
  scores: Record<string, number>;
  noise: boolean;
  threshold: number;
  db: number;
}

// ---------------------------------------------------------------------------
//  Session
// ---------------------------------------------------------------------------

/** Texte provisoire d'une phrase en cours (sous-titres en direct). */
export interface LiveCaption {
  who: string;
  text: string;
}

/** Snapshot complet de la session. */
export interface SessionSnapshot {
  status: SessionStatus;
  mode: SessionMode | null;
  speakers: Record<string, SpeakerStats>;
  dropped: number;
  history: Utterance[];
  live?: LiveCaption | null;
}

/** Compteurs globaux par type de phrase. */
export interface LabelCounts {
  information: number;
  bavardage: number;
  bruit: number;
  cri: number;
}

// ---------------------------------------------------------------------------
//  Configuration
// ---------------------------------------------------------------------------

/** Réglages de l'application (lecture). */
export interface AppConfig {
  app_name: string;
  silence_db: number;
  max_db: number;
  whisper_model: string;
  speaker_backend: string;
  languages: string[];
  speakers: string[];
  topic_filter: boolean;
  use_lexicon: boolean;
  calib_offset_db: number;
}

/** Mise à jour partielle de la configuration. */
export interface ConfigPatch {
  topic_text?: string;
  anchors?: string[];
  use_lexicon?: boolean;
  silence_db?: number;
}

