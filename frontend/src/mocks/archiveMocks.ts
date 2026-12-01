import type {
  Utterance,
  SpeakerStats,
  ArchivedSession,
  ArchivedSessionSummary,
  ArchiveCompareResult,
  ArchiveTrendPoint,
  ArchiveCompareSpeaker,
  TimelineSegment,
  ArchiveTotals,
} from "../types";
import { mockSpeakerStats, mockHistory } from "./mockData";

const _SPEAKERS = ["Rajae", "Houda", "Ibtissam", "Safaa"];

function rand(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function mockArchiveSpeakers(): Record<string, SpeakerStats> {
  const out: Record<string, SpeakerStats> = {};
  for (const name of _SPEAKERS) out[name] = mockSpeakerStats(name, Math.floor(rand(3, 18)));
  return out;
}

function mockArchiveTotals(speakers: Record<string, SpeakerStats>, history: Utterance[], duration: number): ArchiveTotals {
  const n = history.length;
  let info = 0, bav = 0, noise = 0, db = 0, talk = 0;
  for (const u of history) {
    db += u.db_level;
    talk += u.duration_s;
    if (u.label === "information") info++;
    else if (u.label === "bavardage") bav++;
    else noise++;
  }
  const durations = Object.values(speakers).map((s) => s.total_duration_s);
  const total = durations.reduce((a, b) => a + b, 0);
  const max = durations.length ? Math.max(...durations) : 0;
  return {
    n_utterances: n,
    n_speakers: Object.keys(speakers).length,
    avg_db: n ? Math.round((db / n) * 10) / 10 : 0,
    info_pct: n ? Math.round((info / n) * 100) : 0,
    chatter_pct: n ? Math.round((bav / n) * 100) : 0,
    noise_pct: n ? Math.round((noise / n) * 100) : 0,
    labels: { information: info, bavardage: bav, bruit: Math.floor(noise / 2), cri: Math.ceil(noise / 2) },
    talk_time_s: Math.round(talk * 10) / 10,
    duration_s: duration,
    max_share_pct: total ? Math.round((max / total) * 100) : 0,
    top_speaker: _SPEAKERS[Math.floor(Math.random() * _SPEAKERS.length)],
    balance: total ? 0.72 : 0,
    dropped: 0,
  };
}

export function mockArchivedSessions(): ArchivedSessionSummary[] {
  const now = Date.now() / 1000;
  return Array.from({ length: 6 }, (_, i) => {
    const speakers = mockArchiveSpeakers();
    const history = mockHistory(12);
    const duration = 180 + i * 40;
    const totals = mockArchiveTotals(speakers, history, duration);
    return {
      name: `seance_${new Date(now - i * 86400 * 1000).toISOString().slice(0, 10).replace(/-/g, "")}_100000.json`,
      mode: "mic",
      started_at: now - i * 86400,
      ended_at: now - i * 86400 + duration,
      duration_s: duration,
      size: 12000 + i * 1000,
      n_utterances: totals.n_utterances,
      n_speakers: totals.n_speakers,
      avg_db: totals.avg_db,
      info_pct: totals.info_pct,
      chatter_pct: totals.chatter_pct,
      noise_pct: totals.noise_pct,
      balance: totals.balance,
      top_speaker: totals.top_speaker,
      max_share_pct: totals.max_share_pct,
    };
  });
}

export function mockArchivedSession(name: string): ArchivedSession {
  const speakers = mockArchiveSpeakers();
  const history = mockHistory(14);
  const duration = 240;
  const totals = mockArchiveTotals(speakers, history, duration);
  const started = Date.now() / 1000 - 3600;
  const timeline: TimelineSegment[] = history.map((u, i) => ({
    speaker: u.speaker,
    start_s: i * 4,
    end_s: i * 4 + u.duration_s,
    label: u.label,
    db: u.db_level,
  }));
  return {
    name,
    mode: "mic",
    started_at: started,
    ended_at: started + duration,
    duration_s: duration,
    dropped: 0,
    speakers,
    history,
    timeline,
    totals,
    recommendations: [
      { severity: "medium", title: "Participation déséquilibrée", detail: "Les temps de parole sont inégaux." },
      { severity: "low", title: "Séance équilibrée", detail: "Part d'information satisfaisante." },
    ],
  };
}

export function mockArchiveTrends(): ArchiveTrendPoint[] {
  const sessions = mockArchivedSessions().slice().reverse();
  return sessions.map((s) => ({
    name: s.name,
    started_at: s.started_at,
    date: new Date(s.started_at * 1000).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }),
    info_pct: s.info_pct,
    chatter_pct: s.chatter_pct,
    noise_pct: s.noise_pct,
    avg_db: s.avg_db,
    balance: Math.round(s.balance * 100),
    n_utterances: s.n_utterances,
    n_speakers: s.n_speakers,
  }));
}

export function mockArchiveComparison(first: string, second: string): ArchiveCompareResult {
  const a = mockArchivedSession(first);
  const b = mockArchivedSession(second);
  const speakers: Record<string, ArchiveCompareSpeaker> = {};
  const names = Array.from(new Set([...Object.keys(a.speakers), ...Object.keys(b.speakers)]));
  const durA = Object.values(a.speakers).reduce((s, x) => s + x.total_duration_s, 0);
  const durB = Object.values(b.speakers).reduce((s, x) => s + x.total_duration_s, 0);
  for (const name of names) {
    const sa = a.speakers[name];
    const sb = b.speakers[name];
    const da = sa?.total_duration_s ?? 0;
    const db = sb?.total_duration_s ?? 0;
    speakers[name] = {
      name,
      first_duration_s: da,
      second_duration_s: db,
      first_share_pct: durA ? Math.round((da / durA) * 100) : 0,
      second_share_pct: durB ? Math.round((db / durB) * 100) : 0,
      delta_share_pct: (durB ? Math.round((db / durB) * 100) : 0) - (durA ? Math.round((da / durA) * 100) : 0),
      first_info_pct: sa?.info_pct ?? 0,
      second_info_pct: sb?.info_pct ?? 0,
      delta_info_pct: (sb?.info_pct ?? 0) - (sa?.info_pct ?? 0),
    };
  }
  const metricKeys = ["info_pct", "chatter_pct", "noise_pct", "avg_db", "n_utterances", "talk_time_s", "duration_s", "balance", "max_share_pct"];
  const metrics: Record<string, { first: number; second: number; delta: number }> = {};
  for (const k of metricKeys) {
    const va = (a.totals as any)[k] ?? 0;
    const vb = (b.totals as any)[k] ?? 0;
    metrics[k] = { first: va, second: vb, delta: Math.round((vb - va) * 10) / 10 };
  }
  return {
    first: { name: first, totals: a.totals, recommendations: a.recommendations },
    second: { name: second, totals: b.totals, recommendations: b.recommendations },
    speakers,
    metrics,
    verdict: ["La part d'information reste stable.", "Le bruit diminue de 5 points.", "La parole est mieux répartie entre les participants."],
  };
}