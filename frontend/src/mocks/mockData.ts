/**
 * Données mock — permettent au frontend de fonctionner sans backend.
 *
 * Les fonctions génèrent des données réalistes basées sur le vrai pipeline.
 * Utiliser `VITE_USE_MOCK=true` dans .env pour activer le mode mock.
 */
import type {
  Utterance,
  UtteranceLabel,
  SpeakerProfile,
  SpeakerStats,
  SessionSnapshot,
  AppConfig,
  QuickTestResult,
  EnrollResult,
} from "../types";
import type {
  InsightsResult,
  KeywordItem,
  ContributionItem,
  AtmosphereInfo,
} from "../types/api";

// ---------------------------------------------------------------------------
//  Helpers
// ---------------------------------------------------------------------------

let _idCounter = 0;
const uid = (): string => `mock-${++_idCounter}-${Math.random().toString(36).slice(2, 6)}`;

const pick = <T>(arr: T[]): T => arr[Math.floor(Math.random() * arr.length)];
const rand = (min: number, max: number): number => min + Math.random() * (max - min);

// ---------------------------------------------------------------------------
//  Constantes
// ---------------------------------------------------------------------------

const SPEAKERS = ["Rajae", "Houda", "Ibtissam", "Safaa"];

const DEMO_LINES: Array<{ text: string; label: UtteranceLabel; lang: string }> = [
  { text: "Le relais permet de commander une lampe avec l'ESP32", label: "information", lang: "fr" },
  { text: "La fréquence d'échantillonnage doit respecter la condition de Shannon", label: "information", lang: "fr" },
  { text: "Pourquoi le transistor est placé avant le relais ?", label: "information", lang: "fr" },
  { text: "Le capteur de température envoie une tension à l'ADC", label: "information", lang: "fr" },
  { text: "L'autonomie dépend de la consommation moyenne de la batterie", label: "information", lang: "fr" },
  { text: "هذا مثال بسيط للتجربة", label: "information", lang: "ar" },
  { text: "Tu as vu le match hier soir avec tout le monde", label: "bavardage", lang: "fr" },
  { text: "On mange où après le cours aujourd'hui", label: "bavardage", lang: "fr" },
  { text: "J'ai oublié mon chargeur à la maison", label: "bavardage", lang: "fr" },
  { text: "hmm", label: "bruit", lang: "fr" },
  { text: "", label: "cri", lang: "?" },
];

// ---------------------------------------------------------------------------
//  Générateurs
// ---------------------------------------------------------------------------

/** Génère une utterance mock réaliste. */
export function mockUtterance(overrides?: Partial<Utterance>): Utterance {
  const line = pick(DEMO_LINES);
  return {
    id: uid(),
    timestamp: Date.now() / 1000,
    speaker: pick(SPEAKERS),
    db_level: Math.round(rand(42, 95) * 10) / 10,
    duration_s: Math.round(rand(1.5, 6.0) * 10) / 10,
    transcript: line.text,
    label: line.label,
    language: line.lang,
    note: line.label === "information" ? "relais, esp32" : "",
    ...overrides,
  };
}

/** Génère N utterances avec des timestamps croissants. */
export function mockHistory(n: number): Utterance[] {
  const now = Date.now() / 1000;
  return Array.from({ length: n }, (_, i) =>
    mockUtterance({ timestamp: now - (n - i) * 2.5 })
  );
}

/** Génère les stats d'un speaker. */
export function mockSpeakerStats(name: string, n: number): SpeakerStats {
  const infoPct = Math.round(rand(30, 90));
  return {
    name,
    n_utterances: n,
    avg_db: Math.round(rand(48, 75) * 10) / 10,
    info_pct: infoPct,
    noise_pct: 100 - infoPct,
    total_duration_s: Math.round(n * rand(2.5, 4.5) * 10) / 10,
    info_duration_pct: Math.round(rand(infoPct - 10, infoPct + 10)),
    noise_duration_pct: Math.round(rand(100 - infoPct - 10, 100 - infoPct + 10)),
  };
}

/** Génère un snapshot complet. */
export function mockSnapshot(): SessionSnapshot {
  const speakers: Record<string, SpeakerStats> = {};
  for (const name of SPEAKERS) {
    const n = Math.floor(rand(3, 20));
    speakers[name] = mockSpeakerStats(name, n);
  }
  return {
    status: "running",
    mode: "demo",
    speakers,
    dropped: 0,
    history: mockHistory(15),
  };
}

/** Profils des locuteurs. */
export function mockSpeakerProfiles(): SpeakerProfile[] {
  return SPEAKERS.map((name, i) => ({
    name,
    enrolled: i < 2, // les 2 premiers ont un profil
    backend: i < 2 ? "gmm" as const : null,
    enrolled_at: i < 2 ? "2026-10-15T14:30:00Z" : null,
    quality: i < 2 ? "Excellente" : "",
    frames: i < 2 ? Math.floor(rand(1000, 1800)) : null,
  }));
}

/** Configuration mock. */
export function mockConfig(): AppConfig {
  return {
    app_name: "SoundScope",
    silence_db: 43.0,
    max_db: 120.0,
    whisper_model: "base",
    speaker_backend: "gmm",
    languages: ["fr", "ar", "en"],
    speakers: SPEAKERS,
    topic_filter: true,
    use_lexicon: true,
    calib_offset_db: 90.0,
  };
}

/** Résultat d'enrôlement mock. */
export function mockEnrollResult(name: string): EnrollResult {
  return {
    name,
    db: Math.round(rand(55, 75) * 10) / 10,
    frames: Math.floor(rand(800, 1600)),
    quality: "Bonne",
    engine: "gmm",
    warnings: [],
  };
}

/** Résultat du test rapide mock. */
export function mockQuickTest(): QuickTestResult {
  const winner = pick(SPEAKERS);
  const scores: Record<string, number> = {};
  for (const s of SPEAKERS) {
    scores[s] = s === winner ? Math.round(rand(2.0, 5.0) * 100) / 100 : Math.round(rand(-2.0, 1.0) * 100) / 100;
  }
  return {
    who: winner,
    scores,
    noise: false,
    threshold: 1.5,
    db: Math.round(rand(55, 70) * 10) / 10,
  };
}

/** Résultat d'analyse insights mock. */
export function mockInsights(): InsightsResult {
  const kws: KeywordItem[] = [
    { mot: "relais", stem: "relai", score: 5.0 },
    { mot: "transistor", stem: "transistor", score: 4.5 },
    { mot: "ESP32", stem: "esp32", score: 4.0 },
    { mot: "capteur", stem: "capteur", score: 3.5 },
    { mot: "tension", stem: "tension", score: 3.0 },
    { mot: "fréquence", stem: "frequenc", score: 2.5 },
  ];
  const people: Record<string, ContributionItem> = {};
  for (const name of SPEAKERS) {
    people[name] = {
      name,
      secondes: Math.round(rand(20, 80)),
      information: Math.floor(rand(3, 15)),
      bavardage: Math.floor(rand(0, 5)),
      autres: Math.floor(rand(0, 3)),
      mots: [pick(kws).mot, pick(kws).mot],
    };
  }
  const atmo: AtmosphereInfo = {
    label: "Séance studieuse",
    info_pct: 72.0,
    bav_pct: 18.0,
    cris: 1,
    pic_db: 88.5,
  };
  return {
    n: 42,
    topic: "relais, transistor, ESP32",
    keywords: kws,
    expressions: ["capteur température", "condition Shannon"],
    summary: [
      { personne: "Rajae", texte: "Le relais permet de commander une lampe avec l'ESP32" },
      { personne: "Ibtissam", texte: "La fréquence d'échantillonnage doit respecter la condition de Shannon" },
    ],
    people,
    atmosphere: atmo,
  };
}

// ---------------------------------------------------------------------------
//  Messages WebSocket mock (pour simuler le flux)
// ---------------------------------------------------------------------------

export function mockWsUtteranceMessage() {
  return { type: "utterance" as const, data: mockUtterance() };
}

export function mockWsSnapshotMessage() {
  return { type: "snapshot" as const, data: mockSnapshot() };
}

export function mockWsStatusMessage(status: string = "running") {
  return {
    type: "status" as const,
    status,
    message: status === "running"
      ? "Écoute en cours · voix : gmm · Whisper base"
      : "Session arrêtée",
  };
}

