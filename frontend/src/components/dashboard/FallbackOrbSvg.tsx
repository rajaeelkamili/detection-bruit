import React, { useMemo } from "react";
import styles from "./FallbackOrbSvg.module.css";

interface FallbackOrbSvgProps {
  db: number;
  isRunning: boolean;
  theme: "light" | "dark";
}

export const FallbackOrbSvg: React.FC<FallbackOrbSvgProps> = ({ db, isRunning, theme }) => {
  const isDark = theme === "dark";

  // Configuration couleur selon l'état
  const stateColor = useMemo(() => {
    if (!isRunning || db === 0) {
      return {
        stroke: "#818cf8",
        core: isDark ? "rgba(49, 46, 129, 0.4)" : "rgba(238, 242, 255, 0.8)",
        glow: "rgba(129, 140, 248, 0.25)",
      };
    }
    if (db < 50) {
      return {
        stroke: "#10b981",
        core: isDark ? "rgba(6, 78, 59, 0.45)" : "rgba(236, 253, 245, 0.85)",
        glow: "rgba(16, 185, 129, 0.25)",
      };
    }
    if (db <= 65) {
      return {
        stroke: "#3b82f6",
        core: isDark ? "rgba(30, 58, 138, 0.45)" : "rgba(239, 246, 255, 0.85)",
        glow: "rgba(59, 130, 246, 0.25)",
      };
    }
    if (db <= 78) {
      return {
        stroke: "#f59e0b",
        core: isDark ? "rgba(120, 53, 15, 0.45)" : "rgba(255, 251, 235, 0.85)",
        glow: "rgba(245, 158, 11, 0.25)",
      };
    }
    return {
      stroke: "#ef4444",
      core: isDark ? "rgba(127, 29, 29, 0.45)" : "rgba(254, 242, 242, 0.85)",
      glow: "rgba(239, 68, 68, 0.3)",
    };
  }, [isRunning, db, isDark]);

  // Calcul d'arc de jauge
  const size = 190;
  const strokeWidth = 8;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clampedDb = Math.max(0, Math.min(db, 110));
  const progress = isRunning ? Math.min(1, Math.max(0.1, clampedDb / 100)) : 0.05;
  const strokeDashoffset = circumference * (1 - progress);

  return (
    <div className={styles.container}>
      {/* Halo lumineux diffus d'arrière-plan */}
      <div
        className={styles.diffuseGlow}
        style={{
          background: `radial-gradient(circle, ${stateColor.glow} 0%, transparent 70%)`,
        }}
      />

      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className={styles.svg}>
        <defs>
          <radialGradient id="fallbackDiscGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor={stateColor.core} />
            <stop offset="85%" stopColor={stateColor.core} />
            <stop offset="100%" stopColor={stateColor.stroke} stopOpacity="0.4" />
          </radialGradient>
        </defs>

        {/* Disque central translucide */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius - 8}
          fill="url(#fallbackDiscGrad)"
          className={styles.centerDisc}
        />

        {/* Piste de fond */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={isDark ? "rgba(255, 255, 255, 0.08)" : "rgba(17, 22, 51, 0.06)"}
          strokeWidth={strokeWidth}
        />

        {/* Arc de progression animé */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={stateColor.stroke}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
          className={styles.progressArc}
        />
      </svg>
    </div>
  );
};

