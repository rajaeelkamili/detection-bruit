/**
 * Service API REST — SoundScope.
 *
 * Implémente tous les appels HTTP définis dans docs/api_contract.md.
 * Si le mode MOCK est activé (isMock ou VITE_USE_MOCK), retourne directement
 * des données générées par src/mocks sans effectuer de requête réseau.
 */
import { API_BASE_URL, API_TOKEN, authHeaders } from "../config";
import type {
  AppConfig,
  ConfigPatch,
  EnrollResult,
  HistoryResponse,
  InsightsResult,
  LlmRequest,
  LlmResponse,
  OkResponse,
  QuickTestResult,
  SessionSnapshot,
  SpeakerProfile,
  StartSessionRequest,
  ArchivedSession,
  ArchivedSessionSummary,
  ArchiveCompareResult,
  ArchiveTrendPoint,
} from "../types";
import {
  mockConfig,
  mockEnrollResult,
  mockHistory,
  mockInsights,
  mockQuickTest,
  mockSnapshot,
  mockSpeakerProfiles,
  mockArchivedSessions,
  mockArchivedSession,
  mockArchiveComparison,
  mockArchiveTrends,
} from "../mocks";
import { useSessionStore } from "../stores/sessionStore";

/** Jeton dans l'adresse, pour les liens de téléchargement (un lien ne peut pas porter d'en-tête). */
function tokenQuery(): string {
  return API_TOKEN ? `?token=${encodeURIComponent(API_TOKEN)}` : "";
}

class ApiClient {
  private get isMock(): boolean {
    return useSessionStore.getState().isMock;
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;
    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          ...authHeaders(),
          ...(options.headers || {}),
        },
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.error || `Erreur HTTP ${response.status}`);
      }

      useSessionStore.getState().setBackendReachable(true);
      return await response.json();
    } catch (err: unknown) {
      if (err instanceof Error && err.name === "TypeError") {
        // Backend injoignable
        useSessionStore.getState().setBackendReachable(false);
      }
      throw err;
    }
  }

  // --- Configuration ---

  async getConfig(): Promise<AppConfig> {
    if (this.isMock) return mockConfig();
    return this.request<AppConfig>("/api/config");
  }

  async updateConfig(patch: ConfigPatch): Promise<OkResponse> {
    if (this.isMock) return { ok: true, message: "Configuration mock mise à jour" };
    return this.request<OkResponse>("/api/config", {
      method: "PATCH",
      body: JSON.stringify(patch),
    });
  }

  // --- Session ---

  async startSession(mode: "mic" | "demo"): Promise<OkResponse> {
    if (this.isMock) {
      useSessionStore.getState().setStatus("running");
      return { ok: true, message: `Session mock démarrée en mode ${mode}` };
    }
    const body: StartSessionRequest = { mode };
    return this.request<OkResponse>("/api/session/start", {
      method: "POST",
      body: JSON.stringify(body),
    });
  }

  async stopSession(): Promise<OkResponse> {
    if (this.isMock) {
      useSessionStore.getState().setStatus("stopped");
      return { ok: true, message: "Session mock arrêtée" };
    }
    return this.request<OkResponse>("/api/session/stop", {
      method: "POST",
    });
  }

  async getSnapshot(): Promise<SessionSnapshot> {
    if (this.isMock) return mockSnapshot();
    return this.request<SessionSnapshot>("/api/session/snapshot");
  }

  async getHistory(): Promise<HistoryResponse> {
    if (this.isMock) {
      const hist = mockHistory(10);
      return { history: hist, total: hist.length };
    }
    return this.request<HistoryResponse>("/api/session/history");
  }

  async uploadDemoWav(wavBlob: Blob): Promise<OkResponse> {
    if (this.isMock) return { ok: true, message: "Fichier WAV mock traité" };

    const formData = new FormData();
    formData.append("file", wavBlob, "demo.wav");

    const response = await fetch(`${API_BASE_URL}/api/session/demo-wav`, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
    if (!response.ok) throw new Error("Échec upload WAV démo");
    return response.json();
  }

  // --- Locuteurs ---

  async listSpeakers(): Promise<SpeakerProfile[]> {
    if (this.isMock) return mockSpeakerProfiles();
    return this.request<SpeakerProfile[]>("/api/speakers");
  }

  async addSpeaker(name: string): Promise<OkResponse> {
    if (this.isMock) return { ok: true, message: `${name} ajouté (mock)` };
    return this.request<OkResponse>("/api/speakers", {
      method: "POST",
      body: JSON.stringify({ name }),
    });
  }

  async deleteSpeaker(name: string): Promise<OkResponse> {
    if (this.isMock) return { ok: true, message: `${name} supprimé (mock)` };
    return this.request<OkResponse>(`/api/speakers/${encodeURIComponent(name)}`, {
      method: "DELETE",
    });
  }

  async getProfile(name: string): Promise<SpeakerProfile> {
    if (this.isMock) {
      const found = mockSpeakerProfiles().find((p) => p.name === name);
      return (
        found || {
          name,
          enrolled: false,
          backend: null,
          enrolled_at: null,
          quality: "",
          frames: null,
        }
      );
    }
    return this.request<SpeakerProfile>(`/api/speakers/${encodeURIComponent(name)}/profile`);
  }

  async enrollSpeaker(name: string, wavBlob: Blob): Promise<EnrollResult> {
    if (this.isMock) return mockEnrollResult(name);

    const formData = new FormData();
    formData.append("file", wavBlob, `${name}.wav`);

    const response = await fetch(
      `${API_BASE_URL}/api/speakers/${encodeURIComponent(name)}/enroll`,
      {
        method: "POST",
        headers: authHeaders(),
        body: formData,
      }
    );
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Échec de l'enrôlement vocal");
    }
    return response.json();
  }

  async quickTest(wavBlob: Blob): Promise<QuickTestResult> {
    if (this.isMock) return mockQuickTest();

    const formData = new FormData();
    formData.append("file", wavBlob, "quick-test.wav");

    const response = await fetch(`${API_BASE_URL}/api/speakers/quick-test`, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Échec du test rapide");
    }
    return response.json();
  }

  // --- Insights & LLM ---

  async getInsights(): Promise<InsightsResult> {
    if (this.isMock) return mockInsights();
    return this.request<InsightsResult>("/api/insights");
  }

  async summarizeLlm(provider?: "groq" | "gemini" | "anthropic" | null): Promise<LlmResponse> {
    if (this.isMock) {
      return {
        text: "## Résumé IA (Simulation Mock)\n\nLa discussion a porté sur les capteurs et le relais.",
        model: "mock-llm-v1",
        provider: provider || "mock",
      };
    }
    const body: LlmRequest = { provider };
    return this.request<LlmResponse>("/api/llm/summarize", {
      method: "POST",
      body: JSON.stringify(body),
    });
  }

  // --- URLs d'export ---

  getCsvExportUrl(): string {
    return `${API_BASE_URL}/api/export/csv${tokenQuery()}`;
  }

  /** Rapport PDF de la séance en cours (avec résumé IA si une clé est configurée côté backend). */
  getPdfExportUrl(): string {
    return `${API_BASE_URL}/api/export/pdf${tokenQuery()}`;
  }

  getMarkdownExportUrl(): string {
    return `${API_BASE_URL}/api/export/markdown${tokenQuery()}`;
  }

  // --- Archives (historique des séances) ---

  async listArchivedSessions(): Promise<ArchivedSessionSummary[]> {
    if (this.isMock) return mockArchivedSessions();
    return this.request<ArchivedSessionSummary[]>("/api/archive/sessions");
  }

  async getArchivedSession(name: string): Promise<ArchivedSession> {
    if (this.isMock) return mockArchivedSession(name);
    return this.request<ArchivedSession>(`/api/archive/sessions/${encodeURIComponent(name)}`);
  }

  async compareArchivedSessions(first: string, second: string): Promise<ArchiveCompareResult> {
    if (this.isMock) return mockArchiveComparison(first, second);
    return this.request<ArchiveCompareResult>(
      `/api/archive/compare?first=${encodeURIComponent(first)}&second=${encodeURIComponent(second)}`
    );
  }

  async getArchiveTrends(limit: number = 30): Promise<ArchiveTrendPoint[]> {
    if (this.isMock) return mockArchiveTrends();
    return this.request<ArchiveTrendPoint[]>(`/api/archive/trends?limit=${limit}`);
  }

  async deleteArchivedSession(name: string): Promise<OkResponse> {
    if (this.isMock) return { ok: true, message: `${name} supprimée (mock)` };
    const response = await fetch(`${API_BASE_URL}/api/archive/sessions/${encodeURIComponent(name)}`, {
      method: "DELETE",
      headers: authHeaders(),
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Échec de la suppression");
    }
    return response.json();
  }
}

export const api = new ApiClient();

