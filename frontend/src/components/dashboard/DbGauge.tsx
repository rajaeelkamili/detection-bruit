import React from "react";
import { Wind, MessageSquare, Volume2, AlertOctagon } from "lucide-react";
import styles from "./DbGauge.module.css";

interface DbGaugeProps {
  db: number;
  size?: number;
}

export const DbGauge: React.FC<DbGaugeProps> = ({ db, size = 180 }) => {
  const maxDb = 120;
  const clampedDb = Math.max(0, Math.min(db, maxDb));
  const percentage = (clampedDb / maxDb) * 100;

  const getColor = () => {
    if (clampedDb < 50) return "var(--success)";
    if (clampedDb < 75) return "var(--info)";
    if (clampedDb < 95) return "var(--warning)";
    return "var(--danger)";
  };

  const getStateInfo = () => {
    if (clampedDb < 50) return { text: "Calme", icon: <Wind size={14} /> };
    if (clampedDb < 75) return { text: "Conversation", icon: <MessageSquare size={14} /> };
    if (clampedDb < 95) return { text: "Bruyant", icon: <Volume2 size={14} /> };
    return { text: "Critique", icon: <AlertOctagon size={14} /> };
  };

  const strokeWidth = 14;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const arcLength = circumference * 0.75;
  const strokeDashoffset = arcLength - (arcLength * percentage) / 100;

  const color = getColor();
  const stateInfo = getStateInfo();

  return (
    <div className={styles.gaugeContainer} style={{ width: size, height: size }}>
      <svg className={styles.svg} width={size} height={size}>
        <circle
          className={styles.track}
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          strokeDasharray={`${arcLength} ${circumference}`}
          transform={`rotate(135 ${size / 2} ${size / 2})`}
        />
        <circle
          className={styles.indicator}
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={`${arcLength} ${circumference}`}
          strokeDashoffset={strokeDashoffset}
          transform={`rotate(135 ${size / 2} ${size / 2})`}
        />
      </svg>

      <div className={styles.content}>
        <span className={styles.value} style={{ color }}>
          {clampedDb.toFixed(0)}
        </span>
        <span className={styles.unit}>dB</span>
        <div className={styles.labelBadge} style={{ color }}>
          {stateInfo.icon}
          <span>{stateInfo.text}</span>
        </div>
      </div>
    </div>
  );
};

