import React, { useEffect, useMemo } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Activity, MessageSquare, Mic, Volume2, X } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { useUiStore } from "../../stores/uiStore";
import { getAcousticZone } from "../../constants/acoustics";
import { SoundOrb } from "../dashboard/SoundOrb";
import { AnimatedNumber } from "../ui/AnimatedNumber";
import styles from "./StageMode.module.css";

const PERSONA_GRADIENTS: Record<string, string> = {
  Rajae: "var(--persona-rajae)",
  Houda: "var(--persona-houda)",
  Ibtissam: "var(--persona-ibtissam)",
  Safaa: "var(--persona-safaa)",
};

interface KpiProps {
  label: string;
  value: number;
  suffix?: string;
  icon: React.ReactNode;
}

const Kpi: React.FC<KpiProps> = ({ label, value, suffix, icon }) => (
  <div className={styles.kpi}>
    <div className={styles.kpiIcon}>{icon}</div>
    <div className={styles.kpiText}>
      <span className={styles.kpiLabel}>{label}</span>
      <span className={styles.kpiValue}>
        <AnimatedNumber value={value} suffix={suffix} />
      </span>
    </div>
  </div>
);

/**
 * Mode scène : plein écran, orbe géant, constellation des locuteurs,
 * sous-titres en direct et indicateurs clés. Pensé pour la démonstration.
 */
export const StageMode: React.FC = () => {
  const { speakers, history, liveDb, status, live, config } = useSessionStore();
  const setPresentation = useUiStore((state) => state.setPresentation);

  const isRunning = status === "running";
  const zone = getAcousticZone(liveDb, isRunning);

  const speakerNames = useMemo(() => {
    const names = new Set<string>(config?.speakers || ["Rajae", "Houda", "Ibtissam", "Safaa"]);
    Object.keys(speakers).forEach((name) => names.add(name));
    return Array.from(names);
  }, [config, speakers]);

  const kpis = useMemo(() => {
    const total = history.length;
    if (total === 0) {
      return { total: 0, infoPct: 0, noisePct: 0, avgDb: 0 };
    }
    let info = 0;
    let noise = 0;
    let sumDb = 0;
    for (const utterance of history) {
      sumDb += utterance.db_level;
      if (utterance.label === "information") info++;
      else if (utterance.label !== "bavardage") noise++;
    }
    return {
      total,
      infoPct: Math.round((info / total) * 100),
      noisePct: Math.round((noise / total) * 100),
      avgDb: Math.round(sumDb / total),
    };
  }, [history]);

  const activeSpeaker = useMemo(() => {
    if (live?.who) return live.who;
    if (history.length > 0) return history[history.length - 1].speaker;
    return null;
  }, [live, history]);

  const caption = useMemo(() => {
    if (live?.text) return live.text;
    for (let i = history.length - 1; i >= 0; i--) {
      if (history[i].transcript) return history[i].transcript;
    }
    return "";
  }, [live, history]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setPresentation(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [setPresentation]);

  return (
    <motion.div
      className={styles.stage}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.35 }}
      style={{ "--zone-color": zone.color } as React.CSSProperties}
    >
      <div className={styles.aurora} aria-hidden="true" />
      <div className={styles.gridOverlay} aria-hidden="true" />

      <header className={styles.topBar}>
        <div className={styles.brand}>
          <span className={styles.brandIcon}>
            <Activity size={20} strokeWidth={2.2} />
          </span>
          <span className={styles.brandName}>SoundScope</span>
          <span className={styles.stageTag}>Mode scène</span>
        </div>

        <div className={`${styles.liveBadge} ${isRunning ? styles.liveBadgeOn : ""}`}>
          <span className={styles.liveDot} />
          <span>{isRunning ? "En direct" : "En attente"}</span>
          {isRunning && <span className={styles.liveDb}>{Math.round(liveDb)} dB</span>}
        </div>

        <button type="button" className={styles.exitBtn} onClick={() => setPresentation(false)}>
          <X size={16} />
          <span>Quitter</span>
          <kbd className={styles.kbd}>Échap</kbd>
        </button>
      </header>

      <main className={styles.main}>
        <aside className={styles.rail} aria-label="Locuteurs">
          {speakerNames.map((name) => {
            const stats = speakers[name];
            const isActive = activeSpeaker === name;
            const initial = name.slice(0, 1).toUpperCase();
            return (
              <motion.div
                key={name}
                className={`${styles.person} ${isActive ? styles.personActive : ""}`}
                animate={{ scale: isActive ? 1.04 : 1, opacity: isActive || !activeSpeaker ? 1 : 0.62 }}
                transition={{ type: "spring", stiffness: 260, damping: 24 }}
              >
                <span
                  className={styles.avatar}
                  style={{ background: PERSONA_GRADIENTS[name] || "var(--primary-core)" }}
                >
                  {initial}
                  {isActive && <span className={styles.speakingRing} />}
                </span>
                <span className={styles.personMeta}>
                  <strong className={styles.personName}>{name}</strong>
                  <span className={styles.personStats}>
                    {stats && stats.n_utterances > 0
                      ? `${stats.info_pct}% info · ${Math.round(stats.avg_db)} dB`
                      : "En attente"}
                  </span>
                </span>
                {isActive && (
                  <span className={styles.speakingBadge}>
                    <Mic size={11} />
                    parle
                  </span>
                )}
              </motion.div>
            );
          })}
        </aside>

        <section className={styles.orbStage} aria-label="Niveau acoustique de la salle">
          <SoundOrb
            db={isRunning ? liveDb : 0}
            isRunning={isRunning}
            variant="stage"
            themeOverride="dark"
          />
          <div className={styles.zonePill}>
            <span className={styles.zoneDot} />
            <span className={styles.zoneLabel}>{zone.label}</span>
            <span className={styles.zoneHint}>{zone.description}</span>
          </div>
        </section>

        <aside className={styles.kpiRail} aria-label="Indicateurs de la séance">
          <Kpi label="Phrases" value={kpis.total} icon={<MessageSquare size={16} />} />
          <Kpi label="Information" value={kpis.infoPct} suffix="%" icon={<Activity size={16} />} />
          <Kpi label="Bruit & cris" value={kpis.noisePct} suffix="%" icon={<Volume2 size={16} />} />
          <Kpi label="Niveau moyen" value={kpis.avgDb} suffix=" dB" icon={<Mic size={16} />} />
        </aside>
      </main>

      <footer className={styles.captionBar} aria-live="polite">
        <div className={styles.captionWho}>
          <span className={styles.captionAvatar}>
            {(live?.who || activeSpeaker || "?").slice(0, 1).toUpperCase()}
          </span>
          <span>{live?.who || activeSpeaker || "Sous-titres en direct"}</span>
        </div>
        <AnimatePresence mode="wait">
          <motion.p
            key={caption || "empty"}
            className={styles.captionText}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
            {caption || "Démarrez l'écoute : les paroles apparaîtront ici, mot après mot."}
          </motion.p>
        </AnimatePresence>
        <span className={styles.captionHint}>Espace pour lancer · Échap pour quitter</span>
      </footer>
    </motion.div>
  );
};

export default StageMode;
