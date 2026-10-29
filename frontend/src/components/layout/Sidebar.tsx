import React, { useEffect, useState } from "react";
import { SlidersHorizontal, Check, Info } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { api } from "../../services/api";
import styles from "./Sidebar.module.css";

interface SidebarProps {
  isPresentation: boolean;
  onTogglePresentation: () => void;
}

const PERSONA_CONFIG: Record<string, { gradient: string; initial: string }> = {
  Rajae: { gradient: "var(--persona-rajae)", initial: "R" },
  Houda: { gradient: "var(--persona-houda)", initial: "H" },
  Ibtissam: { gradient: "var(--persona-ibtissam)", initial: "I" },
  Safaa: { gradient: "var(--persona-safaa)", initial: "S" },
};

export const Sidebar: React.FC<SidebarProps> = ({
  isPresentation,
  onTogglePresentation,
}) => {
  const {
    config,
    setConfig,
    topic,
    setTopic,
    anchors,
    setAnchors,
    useLexicon,
    setUseLexicon,
  } = useSessionStore();

  const [localTopic, setLocalTopic] = useState(topic);

  useEffect(() => {
    api.getConfig().then((cfg) => {
      setConfig(cfg);
    }).catch((err) => {
      console.warn("Impossible de charger la config initiale :", err);
    });
  }, [setConfig]);

  const handleTopicBlur = () => {
    setTopic(localTopic);
    api.updateConfig({ topic_text: localTopic }).catch(console.error);
  };

  const handleAnchorToggle = (name: string) => {
    const updated = anchors.includes(name)
      ? anchors.filter((a) => a !== name)
      : [...anchors, name];
    setAnchors(updated);
    api.updateConfig({ anchors: updated }).catch(console.error);
  };

  const handleLexiconToggle = () => {
    const next = !useLexicon;
    setUseLexicon(next);
    api.updateConfig({ use_lexicon: next }).catch(console.error);
  };

  const speakersList = config?.speakers || ["Rajae", "Houda", "Ibtissam", "Safaa"];

  return (
    <aside className={styles.sidebar}>
      {/* En-tête Paramètres de session */}
      <div className={styles.header}>
        <div className={styles.titleGroup}>
          <SlidersHorizontal size={18} className={styles.headerIcon} />
          <h2 className={styles.title}>Paramètres de session</h2>
        </div>
        <span className={styles.configBadge}>Config</span>
      </div>

      {/* Mode Présentation Switch */}
      <div className={styles.toggleRow}>
        <div className={styles.toggleMeta}>
          <span className={styles.toggleTitle}>Mode présentation</span>
          <span className={styles.toggleSubtitle}>Interface épurée grand écran</span>
        </div>
        <button
          role="switch"
          aria-checked={isPresentation}
          aria-label="Basculer le mode présentation"
          className={`${styles.switch} ${isPresentation ? styles.switchActive : ""}`}
          onClick={onTogglePresentation}
          type="button"
        >
          <span className={`${styles.switchKnob} ${isPresentation ? styles.knobActive : ""}`} />
        </button>
      </div>

      {/* Sujet du cours */}
      <div className={styles.fieldGroup}>
        <label htmlFor="course-topic" className={styles.fieldLabel}>
          Sujet du cours
        </label>
        <textarea
          id="course-topic"
          className={styles.textarea}
          placeholder="ex. relais, transistor, microcontrôleur ESP32, protocole MQTT..."
          value={localTopic}
          onChange={(e) => setLocalTopic(e.target.value)}
          onBlur={handleTopicBlur}
          rows={3}
        />
      </div>

      {/* Animateur(s) identifié(s) */}
      <div className={styles.fieldGroup}>
        <span className={styles.fieldLabel}>Animateur(s) identifié(s)</span>
        <div className={styles.personaGrid}>
          {speakersList.map((name) => {
            const isActive = anchors.includes(name);
            const persona = PERSONA_CONFIG[name] || {
              gradient: "var(--primary-core)",
              initial: name.charAt(0).toUpperCase(),
            };

            return (
              <button
                key={name}
                type="button"
                className={`${styles.personaChip} ${isActive ? styles.personaChipActive : ""}`}
                onClick={() => handleAnchorToggle(name)}
                aria-pressed={isActive}
              >
                <div className={styles.personaLeft}>
                  <div
                    className={styles.avatarMini}
                    style={{ background: persona.gradient }}
                  >
                    <span>{persona.initial}</span>
                  </div>
                  <span className={styles.personaName}>{name}</span>
                </div>
                {isActive && <Check size={14} className={styles.checkIcon} />}
              </button>
            );
          })}
        </div>
      </div>

      {/* Vocabulaire IoT Switch */}
      <div className={styles.toggleRow}>
        <div className={styles.toggleMeta}>
          <span className={styles.toggleTitle}>Vocabulaire IoT</span>
          <span className={styles.toggleSubtitle}>Modèle acoustique lexical</span>
        </div>
        <button
          role="switch"
          aria-checked={useLexicon}
          aria-label="Activer le vocabulaire IoT"
          className={`${styles.switch} ${useLexicon ? styles.switchActive : ""}`}
          onClick={handleLexiconToggle}
          type="button"
        >
          <span className={`${styles.switchKnob} ${useLexicon ? styles.knobActive : ""}`} />
        </button>
      </div>

      {/* Pied de sidebar : Réglages acoustiques */}
      <div className={styles.footer}>
        <div className={styles.footerHeader}>
          <Info size={14} className={styles.infoIcon} />
          <span className={styles.footerTitle}>Réglages acoustiques</span>
        </div>
        <p className={styles.footerDetails}>
          Silence {config?.silence_db ?? 43} dB · Whisper {config?.whisper_model ?? "base"} · Moteur {config?.speaker_backend ?? "Resemblyzer"} actif
        </p>
      </div>
    </aside>
  );
};
