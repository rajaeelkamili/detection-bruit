/** Types pour l'historique et la comparaison des séances (router /api/archive). */
export interface TimelineSegment {
  speaker: string;
  start_s: number;
  end_s: number;
  label: string;
  db: number;
}

export interface Recommendation {
  severity: "high" | "medium" | "low";
  title: string;
  detail: string;
}

export interface ArchiveTotals {
  n_utterances: number;
  n_speakers: number;
  avg_db: number;
  info_pct: number;
  chatter_pct: number;
  noise_pct: number;
  labels?: Record<string, number>;
  talk_time_s: number;
  duration_s: number;
  max_share_pct: number;
  top_speaker: string | null;
  balance: number;
  dropped: number;
}

export interface ArchivedSessionSummary {
  name: string;
  mode: string;
  started_at: number;
  ended_at: number;
  duration_s: number;
  size: number;
  n_utterances: number;
  n_speakers: number;
  avg_db: number;
  info_pct: number;
  chatter_pct: number;
  noise_pct: number;
  balance: number;
  top_speaker: string | null;
  max_share_pct: number;
}

export interface ArchivedSession {
  name: string;
  mode: string;
  started_at: number;
  ended_at: number;
  duration_s: number;
  dropped: number;
  speakers: Record<string, import("./models").SpeakerStats>;
  history: import("./models").Utterance[];
  timeline: TimelineSegment[];
  totals: ArchiveTotals;
  recommendations: Recommendation[];
}

export interface ArchiveCompareSpeaker {
  name: string;
  first_duration_s: number;
  second_duration_s: number;
  first_share_pct: number;
  second_share_pct: number;
  delta_share_pct: number;
  first_info_pct: number;
  second_info_pct: number;
  delta_info_pct: number;
}

export interface ArchiveCompareMetrics {
  first: number;
  second: number;
  delta: number;
}

export interface ArchiveCompareResult {
  first: { name: string; totals: ArchiveTotals; recommendations: Recommendation[] };
  second: { name: string; totals: ArchiveTotals; recommendations: Recommendation[] };
  speakers: Record<string, ArchiveCompareSpeaker>;
  metrics: Record<string, ArchiveCompareMetrics>;
  verdict: string[];
}

export interface ArchiveTrendPoint {
  name: string;
  started_at: number;
  date: string;
  info_pct: number;
  chatter_pct: number;
  noise_pct: number;
  avg_db: number;
  balance: number;
  n_utterances: number;
  n_speakers: number;
}