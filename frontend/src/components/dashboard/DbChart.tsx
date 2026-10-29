import React, { useMemo } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { useSessionStore } from "../../stores/sessionStore";
import styles from "./DbChart.module.css";

const MAX_CHART_POINTS = 90; // Fenêtre glissante de points

export const DbChart: React.FC = () => {
  const { history, liveDb } = useSessionStore();

  // Mises à jour regroupées & fenêtre glissante
  const { chartData, lastTime, currentDb } = useMemo(() => {
    if (!history || history.length === 0) {
      return {
        chartData: [],
        lastTime: new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
        currentDb: Math.round(liveDb),
      };
    }

    const sliced = history.slice(-MAX_CHART_POINTS);

    const data = sliced.map((u) => {
      const date = new Date(u.timestamp * 1000);
      const timeStr = date.toLocaleTimeString("fr-FR", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      });

      return {
        time: timeStr,
        db_level: Math.round(u.db_level),
        speaker: u.speaker,
      };
    });

    const last = data[data.length - 1];

    return {
      chartData: data,
      lastTime: last ? last.time : "",
      currentDb: Math.round(liveDb > 0 ? liveDb : (last ? last.db_level : 0)),
    };
  }, [history, liveDb]);

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div className={styles.titleMeta}>
          <h3 className={styles.title}>Niveau sonore</h3>
          <span className={styles.subtitle}>Dernières 5 minutes en continu</span>
        </div>
        <div className={styles.badgeWrap}>
          <span className={styles.ambientBadge}>
            <span className={styles.ambientDot} />
            <span>Signal ambiant</span>
          </span>
        </div>
      </div>

      <div className={styles.chartWrapper}>
        {/* Tooltip flottant pinned avec valeur instantanée */}
        <div className={styles.floatingMeasure}>
          <span className={styles.measureDot} />
          <strong className={styles.measureValue}>{currentDb} dB</strong>
          {lastTime && <span className={styles.measureTime}>à {lastTime}</span>}
        </div>

        {chartData.length === 0 ? (
          <div className={styles.emptyContainer}>
            <p>En attente de mesures pour tracer la courbe acoustique...</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={chartData} margin={{ top: 20, right: 10, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#6D5BF0" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="#6D5BF0" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="lineGradient" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#543FD6" />
                  <stop offset="100%" stopColor="#6D5BF0" />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--surface-container-highest)" vertical={false} />
              <XAxis
                dataKey="time"
                stroke="var(--text-outline)"
                tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
                interval="preserveStartEnd"
              />
              <YAxis
                domain={[30, 95]}
                stroke="var(--text-outline)"
                tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
                unit=" dB"
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--surface-card)",
                  borderColor: "var(--surface-stroke)",
                  borderRadius: "12px",
                  color: "var(--text-primary)",
                  fontSize: "12px",
                  boxShadow: "var(--shadow-level-2)",
                }}
                formatter={(val: number) => [`${val} dB`, "Niveau"]}
                labelFormatter={(label: string) => `Heure : ${label}`}
              />
              <Area
                type="monotone"
                dataKey="db_level"
                stroke="url(#lineGradient)"
                strokeWidth={2.5}
                fill="url(#areaGradient)"
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className={styles.bottomAxisRef}>
        <span>Seuil calme &lt; 50 dB</span>
        <span>Seuil parole 50-65 dB</span>
        <span>Alerte &gt; 78 dB</span>
      </div>
    </div>
  );
};
