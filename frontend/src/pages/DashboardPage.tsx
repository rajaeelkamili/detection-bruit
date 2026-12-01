import React, { useMemo } from "react";
import { motion } from "framer-motion";
import {
  MessageSquare,
  GraduationCap,
  MessagesSquare,
  Volume2,
  Sliders,
  ChevronRight,
  Info,
  AlertCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useSessionStore } from "../stores/sessionStore";
import { getAcousticZone } from "../constants/acoustics";
import { AnimatedNumber } from "../components/ui/AnimatedNumber";
import { EmptyState } from "../components/ui/EmptyState";
import { SessionControls } from "../components/dashboard/SessionControls";
const SoundOrb = React.lazy(() => import("../components/dashboard/SoundOrb").then((m) => ({ default: m.SoundOrb })));
import { DbChart } from "../components/dashboard/DbChart";
import { MirroredWave } from "../components/dashboard/MirroredWave";
import { SpeechTreemap } from "../components/dashboard/SpeechTreemap";
import { SpeakerCard } from "../components/dashboard/SpeakerCard";
import { DurationStats } from "../components/dashboard/DurationStats";
import { ActivityLog } from "../components/dashboard/ActivityLog";
import { Timeline } from "../components/dashboard/Timeline";
import styles from "./DashboardPage.module.css";

export const DashboardPage: React.FC = () => {
  const {
    speakers,
    history,
    liveDb,
    status,
    dropped,
    config,
    live,
  } = useSessionStore();

  const isRunning = status === "running";

  // KPIs calculés sur l'ensemble de la séance
  const kpis = useMemo(() => {
    const total = history.length;
    if (total === 0) {
      return { total: 0, infoPct: 0, bavPct: 0, noisePct: 0, avgDb: 0, noisePeaks: 0 };
    }

    let infoCount = 0;
    let bavCount = 0;
    let noiseCount = 0;
    let sumDb = 0;

    for (const u of history) {
      sumDb += u.db_level;
      if (u.label === "information") infoCount++;
      else if (u.label === "bavardage") bavCount++;
      else {
        noiseCount++;
      }
    }

    return {
      total,
      infoPct: Math.round((infoCount / total) * 100),
      bavPct: Math.round((bavCount / total) * 100),
      noisePct: Math.round((noiseCount / total) * 100),
      avgDb: Math.round(sumDb / total),
      noisePeaks: noiseCount,
    };
  }, [history]);

  // Dernier locuteur actif & dernières phrases prononcées
  const { activeSpeaker, lastPhrases } = useMemo(() => {
    const map: Record<string, string> = {};
    let active: string | null = null;

    if (history.length > 0) {
      active = history[history.length - 1].speaker;
      for (let i = history.length - 1; i >= 0; i--) {
        const u = history[i];
        if (!map[u.speaker] && u.transcript) {
          map[u.speaker] = u.transcript;
        }
      }
    }

    return { activeSpeaker: active, lastPhrases: map };
  }, [history]);

  // Détermination de l'état sémantique acoustique actuel
  const acousticState = useMemo(() => {
    const zone = getAcousticZone(liveDb, isRunning);
    const colorClassMap: Record<string, string> = {
      inactive: styles.stateInactive,
      calm: styles.stateCalm,
      dialogue: styles.stateDialogue,
      noisy: styles.stateNoisy,
      scream: styles.stateCritical,
    };
    return {
      label: zone.label,
      colorClass: colorClassMap[zone.key] || styles.stateInactive,
      category: zone.key,
    };
  }, [isRunning, liveDb]);

  // Liste des locuteurs (config + snapshot)
  const speakerNames = useMemo<string[]>(() => {
    const names = new Set<string>(config?.speakers || ["Rajae", "Houda", "Ibtissam", "Safaa"]);
    Object.keys(speakers).forEach((n) => names.add(n));
    return Array.from(names);
  }, [config, speakers]);

  const hasSpeakerData = useMemo(
    () => speakerNames.some((name) => (speakers[name]?.n_utterances ?? 0) > 0),
    [speakerNames, speakers]
  );

  const metricCards = [
    {
      key: "phrases",
      label: "Phrases",
      icon: <MessageSquare size={16} />,
      iconClass: styles.iconNeutral,
      value: kpis.total,
      unit: "",
      caption: "Neutre",
      captionClass: "",
    },
    {
      key: "info",
      label: "Information",
      icon: <GraduationCap size={16} />,
      iconClass: styles.iconInfo,
      value: kpis.infoPct,
      unit: "%",
      caption: "Optimal",
      captionClass: styles.captionOptimal,
    },
    {
      key: "bavardage",
      label: "Bavardage",
      icon: <MessagesSquare size={16} />,
      iconClass: styles.iconBav,
      value: kpis.bavPct,
      unit: "%",
      caption: "Modéré",
      captionClass: styles.captionModerate,
    },
    {
      key: "noise",
      label: "Bruit & Cris",
      icon: <Volume2 size={16} />,
      iconClass: styles.iconNoise,
      value: kpis.noisePct,
      unit: "%",
      caption: `${kpis.noisePeaks} pic${kpis.noisePeaks > 1 ? "s" : ""}`,
      captionClass: "",
    },
    {
      key: "avg",
      label: "Niveau Moyen",
      icon: <Sliders size={16} />,
      iconClass: styles.iconAvg,
      value: kpis.avgDb,
      unit: " dB",
      caption: `Seuil ${Math.round(config?.silence_db ?? 45)}`,
      captionClass: styles.captionThreshold,
    },
  ];

  return (
    <div className={styles.dashboard}>
      {/* 1. Barre de commande supérieure */}
      <SessionControls />

      {/* Alerte si retard du pipeline audio */}
      {dropped > 0 && (
        <div className={styles.droppedWarning}>
          <AlertCircle size={18} />
          <span><strong>{dropped}</strong> segment(s) audio abandonné(s) pour préserver le temps réel.</span>
        </div>
      )}

      {/* 2. Ligne horizontale des 5 tuiles métriques Bento */}
      <section className={styles.metricsGrid}>
        {metricCards.map((metric, index) => (
          <motion.div
            key={metric.key}
            className={styles.metricCard}
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.06, duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className={styles.metricHeader}>
              <span className={styles.metricLabel}>{metric.label}</span>
              <div className={`${styles.metricIconWrap} ${metric.iconClass}`}>
                {metric.icon}
              </div>
            </div>
            <div className={styles.metricValueRow}>
              <span className={styles.metricValue}>
                <AnimatedNumber value={metric.value} />
                {metric.unit && <span className={styles.metricUnit}>{metric.unit}</span>}
              </span>
              <span className={`${styles.metricCaption} ${metric.captionClass}`}>
                {metric.caption}
              </span>
            </div>
          </motion.div>
        ))}
      </section>

      {/* 3. Panneau Dual Bento (Orbe 3D à gauche + Courbe de niveau à droite) */}
      <section className={styles.dualBentoGrid}>
        {/* Orbe Niveau Acoustique de la Salle */}
        <div className={styles.orbCard}>
          <div className={styles.orbCardHeader}>
            <div className={styles.cardTitleWrap}>
              <h3 className={styles.cardTitle}>Niveau acoustique de la salle</h3>
              <Info size={16} className={styles.infoIcon} />
            </div>
            <span className={styles.realtimeBadge}>Temps réel</span>
          </div>

          {/* Zone de l'orbe : hauteur fixe ~260 px, centrée, overflow visible */}
          <div className={styles.orbSection}>
            <React.Suspense fallback={<div style={{height:260}} />}><SoundOrb db={isRunning ? liveDb : 0} isRunning={isRunning} /></React.Suspense>
          </div>

          {/* Pastille d'état SOUS l'orbe (jamais dessus) */}
          <div className={styles.statusPillWrap}>
            <div className={`${styles.statePill} ${acousticState.colorClass}`}>
              <span className={styles.pulseDot} />
              <span>{acousticState.label}</span>
            </div>
          </div>

          {/* Légende des 4 zones acoustiques */}
          <div className={styles.semanticScale}>
            <div
              className={`${styles.scaleStep} ${
                acousticState.category === "calm" ? styles.stepActiveCalm : ""
              }`}
            >
              <div className={`${styles.scaleDot} ${styles.dotCalm}`} />
              <span className={styles.stepTitle}>Calme</span>
              <span className={styles.stepRange}>&lt; 50 dB</span>
            </div>
            <div
              className={`${styles.scaleStep} ${
                acousticState.category === "dialogue" ? styles.stepActiveDialogue : ""
              }`}
            >
              <div className={`${styles.scaleDot} ${styles.dotDialogue}`} />
              <span className={styles.stepTitle}>Dialogue</span>
              <span className={styles.stepRange}>50-65 dB</span>
            </div>
            <div
              className={`${styles.scaleStep} ${
                acousticState.category === "noisy" ? styles.stepActiveNoisy : ""
              }`}
            >
              <div className={`${styles.scaleDot} ${styles.dotNoisy}`} />
              <span className={styles.stepTitle}>Bruyant</span>
              <span className={styles.stepRange}>66-78 dB</span>
            </div>
            <div
              className={`${styles.scaleStep} ${
                acousticState.category === "scream" ? styles.stepActiveScream : ""
              }`}
            >
              <div className={`${styles.scaleDot} ${styles.dotScream}`} />
              <span className={styles.stepTitle}>Cris</span>
              <span className={styles.stepRange}>&gt; 78 dB</span>
            </div>
          </div>
        </div>

        {/* Graphique temporel du niveau sonore */}
        <div className={styles.chartCol}>
          <DbChart />
        </div>
      </section>

      {/* 4. Panneau Split Bento inférieur (Information vs Bavardage + Treemap) */}
      <section className={styles.splitBentoGrid}>
        <MirroredWave infoPct={kpis.infoPct} bavPct={kpis.bavPct} />
        <SpeechTreemap />
      </section>

      {/* 5. Section : Analyse individuelle des locuteurs */}
      <section className={styles.speakersSection}>
        <div className={styles.speakersHeader}>
          <div className={styles.speakersTitleMeta}>
            <h3 className={styles.speakersTitle}>Analyse individuelle</h3>
            <span className={styles.speakersSubtitle}>Détail en temps réel par participant</span>
          </div>

          <Link to="/ia" className={styles.reportLink}>
            <span>Rapport détaillé</span>
            <ChevronRight size={16} />
          </Link>
        </div>
        {live && !speakerNames.includes(live.who) && (
          <p style={{ fontStyle: "italic", opacity: 0.85, margin: "0 0 12px" }}>
            Parole en cours : {live.text} …
          </p>
        )}
        {!hasSpeakerData ? (
          <EmptyState
            title="Aucune donnée pour le moment"
            description="Démarrez l'écoute et parlez : les cartes se rempliront ici avec le temps de parole, les niveaux et la transcription de chacun."
          />
        ) : (
          <div className={styles.speakersGrid}>
            {speakerNames.map((name, index) => {
              const stats = speakers[name] || {
                name,
                n_utterances: 0,
                avg_db: 0,
                info_pct: 0,
                noise_pct: 0,
                total_duration_s: 0,
                info_duration_pct: 0,
                noise_duration_pct: 0,
              };

              return (
                <SpeakerCard
                  key={name}
                  stats={stats}
                  colorIndex={index}
                  lastPhrase={lastPhrases[name]}
                  liveText={live && (live.who === name || (!live.who && name === activeSpeaker)) ? live.text : undefined}
                  isActive={name === activeSpeaker && isRunning}
                />
              );
            })}
          </div>
        )}
      </section>

      {/* 6. Statistiques détaillées par durée */}
      <DurationStats />

      {/* 6.5 Chronologie de la parole */}
      <Timeline history={history} speakers={speakerNames} />

      {/* 7. Journal des analyses récentes */}
      <ActivityLog />
    </div>
  );
};
