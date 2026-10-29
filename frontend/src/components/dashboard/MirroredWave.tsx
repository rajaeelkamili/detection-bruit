import React from "react";
import styles from "./MirroredWave.module.css";

interface MirroredWaveProps {
  infoPct: number;
  bavPct: number;
  noisePct?: number;
}

export const MirroredWave: React.FC<MirroredWaveProps> = ({ infoPct, bavPct }) => {
  // Facteurs d'amplitude dérivés des pourcentages réels
  const infoAmp = Math.max(10, Math.min(45, (infoPct / 100) * 45));
  const bavAmp = Math.max(10, Math.min(45, (bavPct / 100) * 45));

  // Courbes SVG dynamiques
  const infoPath = `M 0 60 Q 30 ${60 - infoAmp}, 60 60 T 120 60 T 180 ${60 - (infoAmp * 0.9)} T 240 60 T 300 ${60 - (infoAmp * 0.7)} T 360 60 T 420 ${60 - (infoAmp * 0.95)} T 460 60 L 460 60 L 0 60 Z`;
  const infoLine = `M 0 60 Q 30 ${60 - infoAmp}, 60 60 T 120 60 T 180 ${60 - (infoAmp * 0.9)} T 240 60 T 300 ${60 - (infoAmp * 0.7)} T 360 60 T 420 ${60 - (infoAmp * 0.95)} T 460 60`;

  const bavPath = `M 0 60 Q 40 ${60 + bavAmp}, 80 60 T 160 60 T 220 ${60 + (bavAmp * 1.05)} T 280 60 T 340 ${60 + (bavAmp * 0.8)} T 400 60 T 460 ${60 + (bavAmp * 0.95)} L 460 60 L 0 60 Z`;
  const bavLine = `M 0 60 Q 40 ${60 + bavAmp}, 80 60 T 160 60 T 220 ${60 + (bavAmp * 1.05)} T 280 60 T 340 ${60 + (bavAmp * 0.8)} T 400 60 T 460 ${60 + (bavAmp * 0.95)}`;

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div className={styles.titleMeta}>
          <h3 className={styles.title}>Information vs Bavardage</h3>
          <span className={styles.subtitle}>Classification acoustique spectrale</span>
        </div>
        <div className={styles.legend}>
          <div className={styles.legendItem}>
            <span className={`${styles.legendDot} ${styles.dotInfo}`} />
            <span className={styles.legendText}>Pédagogique</span>
          </div>
          <div className={styles.legendItem}>
            <span className={`${styles.legendDot} ${styles.dotBav}`} />
            <span className={styles.legendText}>Latéral</span>
          </div>
        </div>
      </div>

      <div className={styles.waveContainer}>
        <svg className={styles.svgWave} viewBox="0 0 460 120" preserveAspectRatio="none">
          <defs>
            <linearGradient id="infoWaveGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#00835A" stopOpacity="0.45" />
              <stop offset="100%" stopColor="#00835A" stopOpacity="0.05" />
            </linearGradient>
            <linearGradient id="bavardageWaveGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#2170E4" stopOpacity="0.05" />
              <stop offset="100%" stopColor="#2170E4" stopOpacity="0.45" />
            </linearGradient>
          </defs>

          {/* Ligne médiane de référence */}
          <line x1="0" y1="60" x2="460" y2="60" stroke="var(--surface-container-highest)" strokeWidth="1" />

          {/* Onde positive : Information */}
          <path d={infoPath} fill="url(#infoWaveGrad)" />
          <path d={infoLine} fill="none" stroke="#00835A" strokeWidth="2" strokeLinecap="round" />

          {/* Onde miroir inversée : Bavardage */}
          <path d={bavPath} fill="url(#bavardageWaveGrad)" />
          <path d={bavLine} fill="none" stroke="#2170E4" strokeWidth="2" strokeLinecap="round" />
        </svg>
      </div>

      <div className={styles.footerRatios}>
        <span>Ratio informationnel mesuré : <strong>{infoPct} %</strong></span>
        <span>Ratio récréatif résiduel : <strong>{bavPct} %</strong></span>
      </div>
    </div>
  );
};

