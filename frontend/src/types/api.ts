/**
 * Types des requêtes et réponses REST — correspondance avec le contrat d'API.
 */
import type { EnrollResult, QuickTestResult, AppConfig, SpeakerProfile } from "./models";

// ---------------------------------------------------------------------------
//  Réponses génériques
// ---------------------------------------------------------------------------

export interface OkResponse {
  ok: boolean;
  message: string;
}

export interface ErrorResponse {
  ok: false;
  error: string;
  detail: string;
}

// ---------------------------------------------------------------------------
//  Session
// ---------------------------------------------------------------------------

export interface StartSessionRequest {
  mode: "mic" | "demo";
}

export interface HistoryResponse {
  history: import("./models").Utterance[];
  total: number;
}

// ---------------------------------------------------------------------------
//  Locuteurs
// ---------------------------------------------------------------------------

export interface AddSpeakerRequest {
  name: string;
}

/** GET /api/speakers → SpeakerProfile[] */
export type SpeakersListResponse = SpeakerProfile[];

/** POST /api/speakers/{name}/enroll → EnrollResult */
export type EnrollResponse = EnrollResult;

/** POST /api/speakers/quick-test → QuickTestResult */
export type QuickTestResponse = QuickTestResult;

// ---------------------------------------------------------------------------
//  Insights & LLM
// ---------------------------------------------------------------------------

export interface LlmRequest {
  provider?: "groq" | "gemini" | "anthropic" | null;
}

export interface LlmResponse {
  text: string;
  model: string;
  provider: string;
}

/** Mot-clé dans l'analyse insights. */
export interface KeywordItem {
  mot: string;
  stem: string;
  score: number;
}

/** Contribution d'une personne dans insights. */
export interface ContributionItem {
  name: string;
  secondes: number;
  information: number;
  bavardage: number;
  autres: number;
  mots: string[];
}

/** Ambiance générale de la séance. */
export interface AtmosphereInfo {
  label: string;
  info_pct: number;
  bav_pct: number;
  cris: number;
  pic_db: number;
}

/** Résultat de GET /api/insights. */
export interface InsightsResult {
  n: number;
  topic: string;
  keywords: KeywordItem[];
  expressions: string[];
  summary: Array<{ personne: string; texte: string }>;
  people: Record<string, ContributionItem>;
  atmosphere: AtmosphereInfo;
}

// ---------------------------------------------------------------------------
//  Config
// ---------------------------------------------------------------------------

/** GET /api/config → AppConfig (réexport pour clarté) */
export type ConfigResponse = AppConfig;

