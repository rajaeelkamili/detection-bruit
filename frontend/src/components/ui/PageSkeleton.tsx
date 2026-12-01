import React from "react";
import styles from "./PageSkeleton.module.css";

/**
 * Squelette de page affiché pendant le chargement d'une route lazy.
 * Reprend la silhouette du tableau de bord pour éviter le saut visuel.
 */
export const PageSkeleton: React.FC = () => {
  return (
    <div className={styles.page} aria-busy="true" aria-label="Chargement de la page">
      <div className={`${styles.hero} skeleton`} />
      <div className={styles.metrics}>
        {Array.from({ length: 5 }).map((_, index) => (
          <div key={index} className={`${styles.metric} skeleton`} />
        ))}
      </div>
      <div className={styles.dual}>
        <div className={`${styles.orb} skeleton`} />
        <div className={`${styles.chart} skeleton`} />
      </div>
      <div className={styles.split}>
        <div className={`${styles.panel} skeleton`} />
        <div className={`${styles.panel} skeleton`} />
      </div>
    </div>
  );
};

export default PageSkeleton;
