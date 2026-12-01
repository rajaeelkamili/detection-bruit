import React, { useMemo } from "react";
import { Activity } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import styles from "./SpeechTreemap.module.css";

const PERSONA_STYLES: Record<string, { bgClass: string; initial: string; badgeClass: string }> = {
  Ibtissam: { bgClass: styles.ibtissamBlock, initial: "I", badgeClass: styles.ibtissamBadge },
  Rajae: { bgClass: styles.rajaeBlock, initial: "R", badgeClass: styles.rajaeBadge },
  Houda: { bgClass: styles.houdaBlock, initial: "H", badgeClass: styles.houdaBadge },
  Safaa: { bgClass: styles.safaaBlock, initial: "S", badgeClass: styles.safaaBadge },
};

export const SpeechTreemap: React.FC = () => {
  const { speakers, config } = useSessionStore();

  const speakerNames = useMemo<string[]>(() => {
    return config?.speakers || ["Ibtissam", "Rajae", "Houda", "Safaa"];
  }, [config]);

  // Calcul du temps total et des pourcentages de parole
  const { totalMinutes, distribution } = useMemo(() => {
    let totalSec = 0;
    speakerNames.forEach((name) => {
      totalSec += speakers[name]?.total_duration_s || 0;
    });

    const isInitial = totalSec === 0;
    const totalMin = Math.round(totalSec / 60);

    // Distribution
    const items = speakerNames.map((name) => {
      const stats = speakers[name];
      const dur = stats?.total_duration_s || 0;
      let pct = isInitial ? 0 : Math.round((dur / totalSec) * 100);
      return {
        name,
        durationSec: dur,
        durationMin: Math.round(dur / 60),
        pct,
      };
    });

    return { totalMinutes: totalMin, distribution: items };
  }, [speakers, speakerNames]);

  // Deux rangées de deux blocs, dont la largeur suit le temps de parole réel.
  const rows = useMemo(() => {
    const sorted = [...distribution].sort((a, b) => b.pct - a.pct);
    return [sorted.slice(0, 2), sorted.slice(2, 4)];
  }, [distribution]);

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div className={styles.titleMeta}>
          <h3 className={styles.title}>Temps de parole</h3>
          <span className={styles.subtitle}>Ventilation par locuteur actif</span>
        </div>
        <span className={styles.totalBadge}>
          Total : {totalMinutes > 0 ? `${totalMinutes} min` : "0 min"}
        </span>
      </div>

      {/* Treemap proportionnel : la surface suit le temps de parole */}
      <div className={styles.treemapGrid}>
        {rows.map((row, rowIndex) => (
          <div className={styles.treemapRow} key={rowIndex}>
            {row.map((item) => {
              const persona = PERSONA_STYLES[item.name] || {
                bgClass: styles.defaultBlock,
                initial: item.name.charAt(0),
                badgeClass: styles.defaultBadge,
              };

              return (
                <div
                  key={item.name}
                  className={`${styles.block} ${persona.bgClass}`}
                  style={{ flexGrow: Math.max(item.pct, 8) }}
                >
                  <div className={styles.blockTop}>
                    <div className={styles.speakerAvatarDisk}>
                      <span>{persona.initial}</span>
                    </div>
                    <span className={styles.speakerName}>{item.name}</span>
                    <span className={styles.miniPct}>{item.pct}%</span>
                  </div>

                  <div className={styles.blockBottom}>
                    <span className={styles.hugePct}>{item.pct}%</span>
                    <span className={styles.durationLabel}>
                      {item.durationMin > 0 ? `${item.durationMin} min` : `${item.durationSec} s`} d'activité
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        ))}
      </div>

      <div className={styles.footer}>
        <Activity size={14} className={styles.footerIcon} />
        <span>Attribution automatique par empreinte vocale (diarisation en continu)</span>
      </div>
    </div>
  );
};

