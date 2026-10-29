import React from "react";
import styles from "./ProgressBar.module.css";

interface ProgressBarProps {
  infoPct: number;
  noisePct: number;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({ infoPct, noisePct }) => {
  const isEmpty = infoPct === 0 && noisePct === 0;

  return (
    <div className={styles.container}>
      {isEmpty ? (
        <div className={styles.emptyBar} />
      ) : (
        <div className={styles.bar}>
          <div
            className={styles.infoSegment}
            style={{ width: `${Math.min(100, Math.max(0, infoPct))}%` }}
            title={`Information : ${infoPct.toFixed(0)} %`}
          />
          <div
            className={styles.noiseSegment}
            style={{ width: `${Math.min(100, Math.max(0, noisePct))}%` }}
            title={`Bruit : ${noisePct.toFixed(0)} %`}
          />
        </div>
      )}
      <div className={styles.legend}>
        <span className={styles.infoText}>● Info {infoPct.toFixed(0)} %</span>
        <span className={styles.noiseText}>● Bruit {noisePct.toFixed(0)} %</span>
      </div>
    </div>
  );
};

