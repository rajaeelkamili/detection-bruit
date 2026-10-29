import React from "react";
import { Hourglass } from "lucide-react";
import type { InsightsResult } from "../../types";
import styles from "./AutoAnalysis.module.css";

interface AutoAnalysisProps {
  insights: InsightsResult;
}

export const AutoAnalysis: React.FC<AutoAnalysisProps> = ({ insights }) => {
  const atmo = insights.atmosphere;
  const isDataSufficient = insights.n >= 5;

  return (
    <div className={styles.card}>
      <div className={styles.topSection}>
        <div className={styles.header}>
          <span className={styles.labelUppercase}>Sujet détecté automatiquement</span>
          <div className={styles.statusBadge}>
            <span className={`${styles.statusDot} ${isDataSufficient ? styles.dotReady : styles.dotPending}`} />
            <span>{isDataSufficient ? "Analyse en cours" : "Pas encore assez de données"}</span>
          </div>
        </div>

        <h2 className={styles.topicHeading}>
          {insights.topic && insights.topic !== "Général" ? insights.topic : "Pas encore de sujet net"}
        </h2>
      </div>

      <div className={styles.metricsPillWell}>
        <div className={styles.metricItem}>
          <span className={`${styles.dot} ${styles.dotInfo}`} />
          <span>{atmo.info_pct.toFixed(0)} % info</span>
        </div>
        <span className={styles.dividerDot}>·</span>
        <div className={styles.metricItem}>
          <span className={`${styles.dot} ${styles.dotBav}`} />
          <span>{atmo.bav_pct.toFixed(0)} % bavardage</span>
        </div>
        <span className={styles.dividerDot}>·</span>
        <div className={styles.metricItem}>
          <span className={`${styles.dot} ${styles.dotNoise}`} />
          <span>Pic : {atmo.pic_db.toFixed(0)} dB</span>
        </div>
      </div>

      <div className={styles.footer}>
        <div className={styles.streamStatus}>
          <Hourglass size={14} className={styles.hourglassIcon} />
          <span>{insights.n > 0 ? `${insights.n} phrases traitées en continu` : "En attente de flux audio continu"}</span>
        </div>
        <span className={styles.thresholdNote}>Seuil minimal : 3 min</span>
      </div>
    </div>
  );
};
