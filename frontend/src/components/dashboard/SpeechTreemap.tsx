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

      {/* Disposition Treemap asymétrique Bento */}
      <div className={styles.treemapGrid}>
        {distribution.map((item, idx) => {
          const persona = PERSONA_STYLES[item.name] || {
            bgClass: styles.defaultBlock,
            initial: item.name.charAt(0),
            badgeClass: styles.defaultBadge,
          };

          // Positions de grille proportionnelles :
          // Premier locuteur (le plus grand, col-span-7 row-span-6)
          // Second locuteur (col-span-5 row-span-3)
          // 3e et 4e (col-span-3 row-span-3 et col-span-2 row-span-3)
          const gridClasses = [
            styles.primarySpeaker,
            styles.secondarySpeaker,
            styles.tertiarySpeaker,
            styles.quaternarySpeaker,
          ];
          const assignedClass = gridClasses[idx] || styles.quaternarySpeaker;

          return (
            <div
              key={item.name}
              className={`${styles.block} ${assignedClass} ${persona.bgClass}`}
            >
              <div className={styles.blockTop}>
                <div className={styles.speakerAvatarDisk}>
                  <span>{persona.initial}</span>
                </div>
                <span className={styles.speakerName}>{item.name}</span>
                {idx > 0 && <span className={styles.miniPct}>{item.pct}%</span>}
              </div>

              <div className={styles.blockBottom}>
                {idx === 0 && <span className={styles.hugePct}>{item.pct}%</span>}
                <span className={styles.durationLabel}>
                  {item.durationMin > 0 ? `${item.durationMin} min` : `${item.durationSec} s`} d'activité
                </span>
              </div>
            </div>
          );
        })}
      </div>

      <div className={styles.footer}>
        <Activity size={14} className={styles.footerIcon} />
        <span>Attribution automatique par empreinte vocale (diarisation en continu)</span>
      </div>
    </div>
  );
};

