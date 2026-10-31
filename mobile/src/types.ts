export interface Stat {
  name: string;
  n_utterances: number;
  avg_db: number;
  info_pct: number;
  noise_pct: number;
  total_duration_s: number;
}

export interface Utterance {
  id: string;
  timestamp: number;
  speaker: string;
  db_level: number;
  transcript: string;
  label: string;
}

export interface Snapshot {
  status: string;
  mode: string | null;
  speakers: Record<string, Stat>;
  history: Utterance[];
  live?: { who: string; text: string } | null;
}

export interface Speaker {
  name: string;
  enrolled: boolean;
  quality: string;
}
