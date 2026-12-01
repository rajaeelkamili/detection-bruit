import React from "react";
import styles from "./EmptyState.module.css";

interface EmptyStateProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
  compact?: boolean;
}

const BARS = [10, 22, 34, 18, 42, 28, 16, 30, 12];

/**
 * État vide unifié : une illustration sonore, un titre, une phrase.
 * Remplace les messages répétés dans les cartes et les journaux.
 */
export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  action,
  compact = false,
}) => {
  return (
    <div className={`${styles.wrap} ${compact ? styles.compact : ""}`}>
      <div className={styles.art} aria-hidden="true">
        <span className={styles.halo} />
        <svg viewBox="0 0 120 120" className={styles.waves}>
          <circle cx="60" cy="60" r="46" className={styles.ring} />
          {BARS.map((height, index) => {
            const x = 18 + index * 9.5;
            return (
              <rect
                key={index}
                x={x}
                y={60 - height / 2}
                width="4"
                height={height}
                rx="2"
                className={styles.bar}
                style={{ animationDelay: `${index * 90}ms` }}
              />
            );
          })}
        </svg>
      </div>
      <h4 className={styles.title}>{title}</h4>
      {description && <p className={styles.description}>{description}</p>}
      {action && <div className={styles.action}>{action}</div>}
    </div>
  );
};

export default EmptyState;
