import React, { useMemo } from "react";
import type { Utterance } from "../../types";
import styles from "./Timeline.module.css";

interface TimelineProps {
  history: Utterance[];
  speakers: string[];
}

const COLOR: Record<string, string> = {
  information: "#3b82f6",
  bavardage: "#a78bfa",
  bruit: "#f59e0b",
  cri: "#ef4444",
};

export const Timeline: React.FC<TimelineProps> = ({ history, speakers }) => {
  const { lanes, total, t0 } = useMemo(() => {
    if (history.length === 0) return { lanes: [], total: 0, t0: 0 };
    const t0 = history[0].timestamp;
    const last = history[history.length - 1];
    const total = Math.max(1, last.timestamp + last.duration_s - t0);
    const laneNames = speakers.length
      ? speakers
      : Array.from(new Set(history.map((h) => h.speaker)));
    return { lanes: laneNames, total, t0 };
  }, [history, speakers]);

  if (history.length === 0) {
    return (
      <section className={styles.timeline}>
        <div className={styles.header}>
          <h3 className={styles.title}>Chronologie de la parole</h3>
        </div>
        <div className={styles.empty}>Aucune phrase pour le moment — la frise se remplira en direct.</div>
      </section>
    );
  }

  return (
    <section className={styles.timeline}>
      <div className={styles.header}>
        <div>
          <h3 className={styles.title}>Chronologie de la parole</h3>
          <span className={styles.subtitle}>{history.length} phrases · {Math.round(total)} s</span>
        </div>
        <div className={styles.legend}>
          {Object.entries(COLOR).map(([label, color]) => (
            <span key={label} className={styles.legendItem}>
              <span className={styles.dot} style={{ background: color }} />
              {label}
            </span>
          ))}
        </div>
      </div>

      <div className={styles.lanes}>
        {lanes.map((name) => {
          const segs = history.filter((h) => h.speaker === name);
          return (
            <div className={styles.lane} key={name}>
              <span className={styles.laneName} title={name}>{name}</span>
              <div className={styles.track}>
                {segs.map((u) => {
                  const start = ((u.timestamp - t0) / total) * 100;
                  const width = Math.max(0.6, (u.duration_s / total) * 100);
                  return (
                    <div
                      key={u.id}
                      className={styles.segment}
                      title={`${u.speaker} · ${u.label} · ${u.duration_s}s · ${u.db_level} dB${u.transcript ? " · " + u.transcript : ""}`}
                      style={{
                        left: `${start}%`,
                        width: `${width}%`,
                        background: COLOR[u.label] || "#94a3b8",
                      }}
                    />
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      <div className={styles.axis}>
        <span>0 s</span>
        <span>{Math.round(total / 2)} s</span>
        <span>{Math.round(total)} s</span>
      </div>
    </section>
  );
};