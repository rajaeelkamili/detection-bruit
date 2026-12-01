import React from "react";
import { motion } from "framer-motion";
import { Activity, Mic, Award } from "lucide-react";
import type { SpeakerStats } from "../../types";
import { useSessionStore } from "../../stores/sessionStore";
import { ProgressBar } from "./ProgressBar";
import styles from "./SpeakerCard.module.css";

interface SpeakerCardProps {
  stats: SpeakerStats;
  colorIndex: number;
  lastPhrase?: string;
  liveText?: string;
  isActive?: boolean;
}

const PERSONA_CONFIG: Record<string, { gradient: string; role: string; initial: string }> = {
  Rajae: { gradient: "var(--persona-rajae)", role: "Apprenant", initial: "R" },
  Houda: { gradient: "var(--persona-houda)", role: "Apprenant", initial: "H" },
  Ibtissam: { gradient: "var(--persona-ibtissam)", role: "Principal", initial: "I" },
  Safaa: { gradient: "var(--persona-safaa)", role: "Apprenant", initial: "S" },
};

export const SpeakerCard: React.FC<SpeakerCardProps> = ({
  stats,
  lastPhrase,
  liveText,
  isActive = false,
}) => {
  const anchors = useSessionStore((state) => state.anchors);
  const isAnchor = anchors.includes(stats.name);
  const isUnknown = stats.name === "Inconnu";

  const persona = PERSONA_CONFIG[stats.name] || {
    gradient: isUnknown ? "linear-gradient(135deg, #787586 0%, #c8c4d7 100%)" : "var(--primary-core)",
    role: "Participant",
    initial: isUnknown ? "?" : stats.name.slice(0, 1).toUpperCase(),
  };

  const isEmpty = stats.n_utterances === 0;

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
      className={`${styles.card} ${isActive ? styles.activeCard : ""}`}
    >
      {/* Header : Avatar, Nom, Rôle & Badge Animateur */}
      <div className={styles.header}>
        <div className={styles.avatarGroup}>
          <div
            className={styles.avatar}
            style={{ background: persona.gradient }}
          >
            {persona.initial}
          </div>
          <div className={styles.meta}>
            <span className={styles.name}>{stats.name}</span>
            <span className={styles.role}>{isAnchor ? "Animateur" : persona.role}</span>
          </div>
        </div>

        {isAnchor && (
          <span className={styles.anchorBadge}>
            <Award size={10} />
            <span>Animateur</span>
          </span>
        )}
      </div>

      {/* Corps : Soit activité/dernière phrase, soit état vide 'Aucune donnée' */}
      {isEmpty ? (
        <div className={styles.emptyState}>
          <Activity size={20} className={styles.emptyIcon} />
          <span className={styles.emptyLabel}>Aucune donnée</span>
        </div>
      ) : (
        <div className={styles.activeState}>
          {isActive && (
            <div className={styles.speakingIndicator}>
              <Mic size={12} className={styles.pulseMic} />
              <span>En cours de parole</span>
            </div>
          )}

          <div className={styles.progressWrap}>
            <ProgressBar infoPct={stats.info_pct} noisePct={stats.noise_pct} />
          </div>

          {liveText ? (
            <p className={styles.lastSpeech} style={{ fontStyle: "italic", opacity: 0.8 }} title={liveText}>
              {liveText} …
            </p>
          ) : (
            lastPhrase && (
              <p className={styles.lastSpeech} title={lastPhrase}>
                « {lastPhrase} »
              </p>
            )
          )}
        </div>
      )}

      {/* Footer : Nombre d'interventions et dB moyen */}
      <div className={styles.footer}>
        <span className={styles.utterances}>
          {stats.n_utterances} intervention{stats.n_utterances > 1 ? "s" : ""}
        </span>
        <span className={styles.avgDb}>
          {isEmpty ? "-- dB" : `${stats.avg_db.toFixed(0)} dB`}
        </span>
      </div>
    </motion.div>
  );
};
