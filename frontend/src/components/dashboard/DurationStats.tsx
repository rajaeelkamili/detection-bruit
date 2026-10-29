import React, { useState } from "react";
import { Clock, ChevronDown, ChevronUp } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import styles from "./DurationStats.module.css";

function formatDuration(seconds: number): string {
  const s = Math.floor(seconds);
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m} min ${rem < 10 ? "0" : ""}${rem} s`;
}

export const DurationStats: React.FC = () => {
  const speakers = useSessionStore((state) => state.speakers);
  const [isOpen, setIsOpen] = useState(true);

  const activeSpeakers = Object.values(speakers).filter(
    (s) => s.name !== "Inconnu" && s.n_utterances > 0
  );

  if (activeSpeakers.length === 0) return null;

  return (
    <div className={styles.expander}>
      <button
        className={styles.expanderHeader}
        onClick={() => setIsOpen((prev) => !prev)}
        aria-expanded={isOpen}
      >
        <span className={styles.title}>
          <Clock size={16} />
          <span>Statistiques par durée de parole</span>
        </span>
        <span className={styles.arrow}>
          {isOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </span>
      </button>

      {isOpen && (
        <div className={styles.grid}>
          {activeSpeakers.map((s) => (
            <div key={s.name} className={styles.card}>
              <h4 className={styles.speakerName}>{s.name}</h4>
              <p className={styles.duration}>
                Temps total : <strong>{formatDuration(s.total_duration_s)}</strong>
              </p>
              <div className={styles.comparison}>
                <div>
                  <span className={styles.metricLabel}>Info</span>
                  <div className={styles.metricValues}>
                    <span>Phrases : {s.info_pct.toFixed(0)} %</span>
                    <span>Durée : {s.info_duration_pct.toFixed(0)} %</span>
                  </div>
                </div>
                <div>
                  <span className={styles.metricLabel}>Bruit</span>
                  <div className={styles.metricValues}>
                    <span>Phrases : {s.noise_pct.toFixed(0)} %</span>
                    <span>Durée : {s.noise_duration_pct.toFixed(0)} %</span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

