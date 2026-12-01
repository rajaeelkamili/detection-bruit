import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { RefreshCw, BarChart3, GitCompare } from "lucide-react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { api } from "../services/api";
import type {
  ArchivedSession,
  ArchivedSessionSummary,
  ArchiveCompareResult,
  ArchiveTrendPoint,
} from "../types";
import { EmptyState } from "../components/ui/EmptyState";
import styles from "./HistoryPage.module.css";

const formatDate = (ts: number) =>
  ts ? new Date(ts * 1000).toLocaleString("fr-FR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : "—";

const formatDuration = (s: number) => {
  if (!s) return "—";
  const m = Math.floor(s / 60);
  const r = Math.round(s % 60);
  return m > 0 ? `${m} min ${r}s` : `${r}s`;
};

export const HistoryPage: React.FC = () => {
  const [sessions, setSessions] = useState<ArchivedSessionSummary[]>([]);
  const [trends, setTrends] = useState<ArchiveTrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [first, setFirst] = useState<string>("");
  const [second, setSecond] = useState<string>("");
  const [detail, setDetail] = useState<ArchivedSession | null>(null);
  const [comparison, setComparison] = useState<ArchiveCompareResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [list, tr] = await Promise.all([api.listArchivedSessions(), api.getArchiveTrends()]);
      setSessions(list);
      setTrends(tr);
      if (!first && list.length) setFirst(list[0].name);
      if (!second && list.length > 1) setSecond(list[1].name);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur de chargement");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const showDetail = async (name: string) => {
    setBusy(true);
    setError(null);
    setComparison(null);
    try {
      setDetail(await api.getArchivedSession(name));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur");
    } finally {
      setBusy(false);
    }
  };

  const compare = async () => {
    if (!first || !second || first === second) return;
    setBusy(true);
    setError(null);
    setDetail(null);
    try {
      setComparison(await api.compareArchivedSessions(first, second));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur");
    } finally {
      setBusy(false);
    }
  };

  const removeSession = async (name: string) => {
    if (!window.confirm(`Supprimer la séance ${name} ?`)) return;
    try {
      await api.deleteArchivedSession(name);
      setSessions((s) => s.filter((x) => x.name !== name));
      setTrends((t) => t.filter((x) => x.name !== name));
      if (first === name) setFirst("");
      if (second === name) setSecond("");
      if (detail?.name === name) setDetail(null);
      if (comparison?.first.name === name || comparison?.second.name === name) setComparison(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur");
    }
  };

  if (loading) {
    return <div className={styles.empty}>Chargement de l'historique…</div>;
  }

  if (sessions.length === 0) {
    return (
      <div className={styles.page}>
        <header className={styles.header}>
          <div>
            <h1 className={styles.title}>Historique des séances</h1>
            <p className={styles.subtitle}>Aucune séance enregistrée pour le moment.</p>
          </div>
        </header>
        <EmptyState
          title="Pas encore de séance"
          description="Arrêtez une séance micro pour qu'elle soit enregistrée automatiquement. En mode démo (MOCK), des séances fictives sont générées."
        />
      </div>
    );
  }

  return (
    <motion.div className={styles.page} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>Historique des séances</h1>
          <p className={styles.subtitle}>{sessions.length} séance(s) enregistrée(s) · comparez-les pour suivre la progression.</p>
        </div>
        <div className={styles.toolbar}>
          <select className={styles.select} value={first} onChange={(e) => setFirst(e.target.value)}>
            <option value="">— Séance A —</option>
            {sessions.map((s) => (
              <option key={s.name} value={s.name}>{formatDate(s.started_at)} · {s.n_utterances} phrases</option>
            ))}
          </select>
          <select className={styles.select} value={second} onChange={(e) => setSecond(e.target.value)}>
            <option value="">— Séance B —</option>
            {sessions.map((s) => (
              <option key={s.name} value={s.name}>{formatDate(s.started_at)} · {s.n_utterances} phrases</option>
            ))}
          </select>
          <button className={styles.btn} onClick={compare} disabled={!first || !second || first === second || busy}>
            <GitCompare size={14} style={{ marginRight: 6, verticalAlign: "middle" }} />
            Comparer
          </button>
          <button className={styles.btnGhost} onClick={load} disabled={busy}>
            <RefreshCw size={14} style={{ marginRight: 6, verticalAlign: "middle" }} />
            Actualiser
          </button>
        </div>
      </header>

      {error && <div className={styles.empty}>{error}</div>}

      <div className={styles.grid}>
        <div className={styles.list}>
          {sessions.map((s) => (
            <div
              key={s.name}
              className={`${styles.card} ${detail?.name === s.name ? styles.cardSelected : ""}`}
              onClick={() => showDetail(s.name)}
            >
              <div className={styles.cardTitle}>{formatDate(s.started_at)}</div>
              <div className={styles.cardMeta}>
                {formatDuration(s.duration_s)} · {s.n_speakers} participants · {s.mode}
              </div>
              <div className={styles.kpiRow}>
                <span className={styles.kpi}>Info {s.info_pct}%</span>
                <span className={styles.kpi}>Bruit {s.noise_pct}%</span>
                <span className={styles.kpi}>{s.avg_db} dB</span>
                <span className={styles.kpi}>Équilibre {Math.round(s.balance * 100)}%</span>
              </div>
              <button
                className={styles.btnGhost}
                style={{ marginTop: 8, padding: "4px 8px", fontSize: 11 }}
                onClick={(e) => { e.stopPropagation(); removeSession(s.name); }}
              >
                Supprimer
              </button>
            </div>
          ))}
        </div>

        <div>
          {comparison ? (
            <ComparisonPanel comparison={comparison} />
          ) : detail ? (
            <DetailPanel session={detail} />
          ) : (
            <div className={styles.panel}>
              <h2 className={styles.panelTitle}>Sélectionnez une séance</h2>
              <p className={styles.subtitle}>Cliquez sur une carte à gauche pour voir le détail, ou comparez deux séances.</p>
            </div>
          )}
        </div>
      </div>

      <div className={styles.chartCard}>
        <h2 className={styles.panelTitle} style={{ marginBottom: 12 }}>
          <BarChart3 size={16} style={{ marginRight: 8, verticalAlign: "middle" }} />
          Évolution des indicateurs
        </h2>
        <div style={{ width: "100%", height: 260 }}>
          <ResponsiveContainer>
            <LineChart data={trends} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--surface-stroke)" />
              <XAxis dataKey="date" tick={{ fontSize: 10, fill: "var(--text-secondary)" }} />
              <YAxis tick={{ fontSize: 10, fill: "var(--text-secondary)" }} />
              <Tooltip contentStyle={{ background: "var(--surface-card)", border: "1px solid var(--surface-stroke)", borderRadius: 8 }} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Line type="monotone" dataKey="info_pct" name="Information %" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="noise_pct" name="Bruit %" stroke="#ef4444" strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="avg_db" name="Niveau dB" stroke="#f59e0b" strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="balance" name="Équilibre %" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </motion.div>
  );
};

const DetailPanel: React.FC<{ session: ArchivedSession }> = ({ session }) => {
  const t = session.totals;
  return (
    <div className={styles.panel}>
      <div>
        <h2 className={styles.panelTitle}>{new Date(session.started_at * 1000).toLocaleString("fr-FR")}</h2>
        <p className={styles.subtitle}>{session.mode} · {formatDuration(session.duration_s)} · {session.dropped} abandon(s)</p>
      </div>

      <div className={styles.statsGrid}>
        <Stat label="Phrases" value={t.n_utterances} />
        <Stat label="Participants" value={t.n_speakers} />
        <Stat label="Niveau moyen" value={`${t.avg_db} dB`} />
        <Stat label="Information" value={`${t.info_pct}%`} />
        <Stat label="Bavardage" value={`${t.chatter_pct}%`} />
        <Stat label="Bruit & cris" value={`${t.noise_pct}%`} />
        <Stat label="Temps de parole" value={formatDuration(t.talk_time_s)} />
        <Stat label="Équilibre" value={`${Math.round(t.balance * 100)}%`} />
        <Stat label="Monopole" value={`${t.max_share_pct}% (${t.top_speaker ?? "—"})`} />
      </div>

      <div>
        <h3 className={styles.panelTitle}>Par participant</h3>
        <div style={{ marginTop: 8 }}>
          {Object.values(session.speakers).map((sp) => (
            <div className={styles.speakerRow} key={sp.name}>
              <span style={{ fontWeight: 600 }}>{sp.name}</span>
              <div className={styles.bar}>
                <div className={styles.barFill} style={{ width: `${sp.info_pct}%`, background: "#3b82f6" }} />
              </div>
              <div className={styles.bar}>
                <div className={styles.barFill} style={{ width: `${sp.noise_pct}%`, background: "#ef4444" }} />
              </div>
              <span style={{ textAlign: "right" }}>{sp.n_utterances}</span>
            </div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 12, marginTop: 8, fontSize: 11, color: "var(--text-secondary)" }}>
          <span><span style={{ display: "inline-block", width: 10, height: 10, background: "#3b82f6", marginRight: 4, borderRadius: 2 }} />Information %</span>
          <span><span style={{ display: "inline-block", width: 10, height: 10, background: "#ef4444", marginRight: 4, borderRadius: 2 }} />Bruit %</span>
        </div>
      </div>

      <div className={styles.tips}>
        {session.recommendations.map((r, i) => (
          <div key={i} className={`${styles.tip} ${styles[`tip${r.severity.charAt(0).toUpperCase()}${r.severity.slice(1)}`]}`}>
            <div className={styles.tipTitle}>{r.title}</div>
            <div className={styles.tipDetail}>{r.detail}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

const ComparisonPanel: React.FC<{ comparison: ArchiveCompareResult }> = ({ comparison }) => {
  const c = comparison;
  const deltaClass = (d: number) => (d > 0 ? styles.deltaUp : d < 0 ? styles.deltaDown : styles.deltaFlat);
  const fmt = (d: number) => (d > 0 ? `+${d}` : `${d}`);
  return (
    <div className={styles.panel}>
      <h2 className={styles.panelTitle}>Comparaison de deux séances</h2>
      <div className={styles.statsGrid}>
        {["info_pct", "chatter_pct", "noise_pct", "avg_db", "n_utterances", "balance", "max_share_pct"].map((k) => {
          const m = c.metrics[k];
          if (!m) return null;
          const labels: Record<string, string> = {
            info_pct: "Information %",
            chatter_pct: "Bavardage %",
            noise_pct: "Bruit %",
            avg_db: "Niveau dB",
            n_utterances: "Phrases",
            balance: "Équilibre %",
            max_share_pct: "Monopole %",
          };
          return (
            <div className={styles.stat} key={k}>
              <span className={styles.statLabel}>{labels[k]}</span>
              <span className={styles.statValue}>{m.second}</span>
              <span className={`${styles.delta} ${deltaClass(m.delta)}`}>{fmt(m.delta)} vs {m.first}</span>
            </div>
          );
        })}
      </div>

      <div>
        <h3 className={styles.panelTitle}>Par participant</h3>
        <div style={{ marginTop: 8 }}>
          {Object.values(c.speakers).map((sp) => (
            <div className={styles.speakerRow} key={sp.name}>
              <span style={{ fontWeight: 600 }}>{sp.name}</span>
              <div className={styles.bar}>
                <div className={styles.barFill} style={{ width: `${sp.first_share_pct}%`, background: "#94a3b8" }} />
              </div>
              <div className={styles.bar}>
                <div className={styles.barFill} style={{ width: `${sp.second_share_pct}%`, background: "#3b82f6" }} />
              </div>
              <span className={`${styles.delta} ${deltaClass(sp.delta_share_pct)}`}>{fmt(sp.delta_share_pct)}</span>
            </div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 12, marginTop: 8, fontSize: 11, color: "var(--text-secondary)" }}>
          <span><span style={{ display: "inline-block", width: 10, height: 10, background: "#94a3b8", marginRight: 4, borderRadius: 2 }} />Séance A</span>
          <span><span style={{ display: "inline-block", width: 10, height: 10, background: "#3b82f6", marginRight: 4, borderRadius: 2 }} />Séance B</span>
        </div>
      </div>

      <div className={styles.tips}>
        {c.verdict.map((v, i) => (
          <div key={i} className={`${styles.tip} ${styles.tipLow}`}>
            <div className={styles.tipDetail}>{v}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

const Stat: React.FC<{ label: string; value: string | number }> = ({ label, value }) => (
  <div className={styles.stat}>
    <span className={styles.statLabel}>{label}</span>
    <span className={styles.statValue}>{value}</span>
  </div>
);