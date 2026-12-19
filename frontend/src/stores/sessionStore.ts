/**
 * Store Zustand global — État temps réel de SoundScope.
 *
 * Responsabilités :
 * - Stocker l'état de la session (statut, mode, dropped, stats par locuteur).
 * - Maintenir un historique borné en mémoire (max 500 phrases).
 * - Exposer des états explicites : micStatus, wsStatus (audio et dashboard), backendReachable, isMock.
 * - Stocker le niveau dB live instantané calculé côté navigateur.
 */
import { create } from "zustand";
import type {
  AppConfig,
  LiveCaption,
  SessionSnapshot,
  SessionStatus,
  SessionMode,
  SpeakerStats,
  Utterance,
} from "../types";
import { IS_MOCK_ENV } from "../config";
import { mockUtterance } from "../mocks";

export type MicStatus = "idle" | "requesting" | "granted" | "denied" | "error";

export type ConnectionState = "disconnected" | "connecting" | "connected" | "error";

export interface WsStatusState {
  audio: ConnectionState;
  dashboard: ConnectionState;
}

export interface SessionState {
  // États de connectivité et périphériques
  micStatus: MicStatus;
  wsStatus: WsStatusState;
  backendReachable: boolean;
  isMock: boolean;

  // État session
  status: SessionStatus;
  mode: SessionMode | null;
  liveDb: number;
  dropped: number;
  speakers: Record<string, SpeakerStats>;
  history: Utterance[]; // Borné à 500 éléments
  live: LiveCaption | null; // Texte provisoire en cours

  // Configuration locale & filtres
  config: AppConfig | null;
  topic: string;
  anchors: string[];
  useLexicon: boolean;

  // Actions
  setMicStatus: (status: MicStatus) => void;
  setWsAudioStatus: (status: ConnectionState) => void;
  setWsDashboardStatus: (status: ConnectionState) => void;
  setBackendReachable: (reachable: boolean) => void;
  setLiveDb: (db: number) => void;
  setMockMode: (isMock: boolean) => void;

  applySnapshot: (snapshot: SessionSnapshot) => void;
  addUtterance: (utterance: Utterance) => void;
  setStatus: (status: SessionStatus) => void;
  setLive: (live: LiveCaption | null) => void;
  setConfig: (config: AppConfig) => void;
  setTopic: (topic: string) => void;
  setAnchors: (anchors: string[]) => void;
  setUseLexicon: (useLexicon: boolean) => void;

  // Simulation mock locale (si backend indisponible ou mode test)
  simulateMockTick: () => void;
  resetSession: () => void;
}

const MAX_HISTORY_LENGTH = 500;

export const useSessionStore = create<SessionState>((set, get) => ({
  // Valeurs initiales
  micStatus: "idle",
  wsStatus: {
    audio: "disconnected",
    dashboard: "disconnected",
  },
  backendReachable: false,
  isMock: IS_MOCK_ENV,

  status: "idle",
  mode: null,
  liveDb: 0.0,
  dropped: 0,
  speakers: {},
  history: [],
  live: null,

  config: null,
  topic: "",
  anchors: [],
  useLexicon: true,

  // Setters de connectivité
  setMicStatus: (micStatus) => set({ micStatus }),
  setWsAudioStatus: (status) =>
    set((state) => ({ wsStatus: { ...state.wsStatus, audio: status } })),
  setWsDashboardStatus: (status) =>
    set((state) => ({ wsStatus: { ...state.wsStatus, dashboard: status } })),
  setBackendReachable: (backendReachable) => set({ backendReachable }),
  setLiveDb: (liveDb) => set({ liveDb }),
  setMockMode: (isMock) => set({ isMock }),

  // Application des mises à jour WebSocket / API
  applySnapshot: (snapshot) => {
    set((state) => {
      // Fusionner l'historique en respectant la limite de 500 entrées
      const combinedHistory = snapshot.history && snapshot.history.length > 0
        ? snapshot.history.slice(-MAX_HISTORY_LENGTH)
        : state.history;

      return {
        status: snapshot.status,
        mode: snapshot.mode,
        speakers: snapshot.speakers || state.speakers,
        dropped: snapshot.dropped,
        history: combinedHistory,
        live: snapshot.live ?? null,
      };
    });
  },

  addUtterance: (utterance) => {
    set((state) => {
      // 1. Ajouter la phrase à l'historique borné
      const newHistory = [...state.history, utterance].slice(-MAX_HISTORY_LENGTH);

      // 2. Mettre à jour les stats du locuteur
      const spkName = utterance.speaker;
      const currentStats = state.speakers[spkName];
      const isInfo = utterance.label === "information";
      const isNoise = utterance.label === "bruit" || utterance.label === "cri";

      let updatedSpeakers = { ...state.speakers };
      // Un locuteur inconnu peut apparaître en cours de séance : on crée sa fiche
      // au lieu de laisser les cartes vides.
      const baseStats = currentStats ?? {
        name: spkName,
        n_utterances: 0,
        avg_db: 0,
        info_pct: 0,
        noise_pct: 0,
        total_duration_s: 0,
        info_duration_pct: 0,
        noise_duration_pct: 0,
      };

      const newN = baseStats.n_utterances + 1;
      const infoCount = Math.round((baseStats.info_pct / 100) * baseStats.n_utterances) + (isInfo ? 1 : 0);
      const noiseCount = Math.round((baseStats.noise_pct / 100) * baseStats.n_utterances) + (isNoise ? 1 : 0);
      const newDuration = baseStats.total_duration_s + utterance.duration_s;

      updatedSpeakers[spkName] = {
        ...baseStats,
        n_utterances: newN,
        avg_db: Math.round(((baseStats.avg_db * baseStats.n_utterances + utterance.db_level) / newN) * 10) / 10,
        info_pct: Math.round((infoCount / newN) * 100),
        noise_pct: Math.round((noiseCount / newN) * 100),
        total_duration_s: Math.round(newDuration * 10) / 10,
      };

      return {
        history: newHistory,
        speakers: updatedSpeakers,
        live: null, // la phrase finale remplace le texte provisoire
        // En mode démo (aucun flux micro côté navigateur), le niveau affiché suit la dernière phrase simulée.
        ...(state.mode === "demo" ? { liveDb: utterance.db_level } : {}),
      };
    });
  },

  setStatus: (status) => set({ status }),
  setLive: (live) => set({ live }),
  setConfig: (config) =>
    set({
      config,
      topic: config.topic_filter ? get().topic : "",
      useLexicon: config.use_lexicon,
    }),
  setTopic: (topic) => set({ topic }),
  setAnchors: (anchors) => set({ anchors }),
  setUseLexicon: (useLexicon) => set({ useLexicon }),

  simulateMockTick: () => {
    const state = get();
    if (!state.isMock || state.status !== "running") return;
    const newUtterance = mockUtterance();
    // En mode mock, le niveau « live » vient de la dernière phrase simulée.
    get().setLiveDb(newUtterance.db_level);
    get().addUtterance(newUtterance);
  },

  resetSession: () => {
    set({
      status: "idle",
      mode: null,
      liveDb: 0.0,
      dropped: 0,
      speakers: {},
      history: [],
      live: null,
    });
  },
}));
