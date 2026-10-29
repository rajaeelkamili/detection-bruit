import React from "react";
import { Users } from "lucide-react";
import type { ContributionItem } from "../../types";
import styles from "./SpeakingTime.module.css";

interface SpeakingTimeProps {
  people: Record<string, ContributionItem>;
}

const PERSONA_CONFIG: Record<string, { gradient: string; color: string; initial: string }> = {
  Ibtissam: { gradient: "var(--persona-ibtissam)", color: "#0d9488", initial: "I" },
  Rajae: { gradient: "var(--persona-rajae)", color: "#7c3aed", initial: "R" },
  Houda: { gradient: "var(--persona-houda)", color: "#f43f5e", initial: "H" },
  Safaa: { gradient: "var(--persona-safaa)", color: "#d97706", initial: "S" },
};

export const SpeakingTime: React.FC<SpeakingTimeProps> = ({ people }) => {
  const list = Object.values(people || {});
  if (list.length === 0) return null;

  const totalSeconds = list.reduce((acc, p) => acc + p.secondes, 0) || 1;

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div className={styles.titleWrap}>
          <Users size={20} className={styles.headerIcon} />
          <h3 className={styles.title}>Temps de parole et contributions de chacun</h3>
        </div>
        <span className={styles.badge}>Détail chronologique</span>
      </div>

      <div className={styles.list}>
        {list.map((p) => {
          const sharePct = Math.round((p.secondes / totalSeconds) * 100);
          const persona = PERSONA_CONFIG[p.name] || {
            gradient: "var(--primary-core)",
            color: "var(--primary-core)",
            initial: p.name.charAt(0),
          };

          return (
            <div key={p.name} className={styles.personRow}>
              <div className={styles.personInfo}>
                <div className={styles.avatarMini} style={{ background: persona.gradient }}>
                  {persona.initial}
                </div>
                <strong className={styles.personName}>{p.name}</strong>
                <span className={styles.shareBadge}>{sharePct} %</span>
              </div>

              <div className={styles.trackCol}>
                <div className={styles.barTrack}>
                  <div
                    className={styles.barFill}
                    style={{
                      width: `${sharePct}%`,
                      background: persona.color,
                    }}
                  />
                </div>
              </div>

              <div className={styles.statsCol}>
                <span>{p.secondes.toFixed(0)} s de parole</span>
                <span className={styles.sep}>·</span>
                <span className={styles.infoSpan}>{p.information} info</span>
                <span className={styles.sep}>·</span>
                <span className={styles.bavSpan}>{p.bavardage} bavardage</span>
                {p.mots && p.mots.length > 0 && (
                  <>
                    <span className={styles.sep}>·</span>
                    <span className={styles.words}>Mots : {p.mots.slice(0, 4).join(", ")}</span>
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
