import React, { useMemo } from "react";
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
import { SessionControls } from "../components/dashboard/SessionControls";
const SoundOrb = React.lazy(() => import("../components/dashboard/SoundOrb").then((m) => ({ default: m.SoundOrb })));
import { DbChart } from "../components/dashboard/DbChart";
import { MirroredWave } from "../components/dashboard/MirroredWave";
import { SpeechTreemap } from "../components/dashboard/SpeechTreemap";
import { SpeakerCard } from "../components/dashboard/SpeakerCard";
import { DurationStats } from "../components/dashboard/DurationStats";
import { ActivityLog } from "../components/dashboard/ActivityLog";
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
    const current = isRunning ? liveDb : 0;
    if (current === 0) return { label: "Inactif", colorClass: styles.stateInactive, category: "none" };
    if (current < 50) return { label: "Calme", colorClass: styles.stateCalm, category: "calm" };
    if (current <= 65) return { label: "Dialogue", colorClass: styles.stateDialogue, category: "dialogue" };
    if (current <= 78) return { label: "Bruyant", colorClass: styles.stateNoisy, category: "noisy" };
    return { label: "Cris", colorClass: styles.stateCritical, category: "scream" };
  }, [isRunning, liveDb]);

  // Liste des locuteurs (config + snapshot)
  const speakerNames = useMemo<string[]>(() => {
    const names = new Set<string>(config?.speakers || ["Rajae", "Houda", "Ibtissam", "Safaa"]);
    Object.keys(speakers).forEach((n) => names.add(n));
    return Array.from(names);
  }, [config, speakers]);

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
        {/* Tuile 1 : Phrases */}
        <div className={styles.metricCard}>
          <div className={styles.metricHeader}>
            <span className={styles.metricLabel}>Phrases</span>
            <div className={`${styles.metricIconWrap} ${styles.iconNeutral}`}>
              <MessageSquare size={16} />
            </div>
          </div>
          <div className={styles.metricValueRow}>
            <span className={styles.metricValue}>{kpis.total}</span>
            <span className={styles.metricCaption}>Neutre</span>
          </div>
        </div>

        {/* Tuile 2 : Information */}
        <div className={styles.metricCard}>
          <div className={styles.metricHeader}>
            <span className={styles.metricLabel}>Information</span>
            <div className={`${styles.metricIconWrap} ${styles.iconInfo}`}>
              <GraduationCap size={16} />
            </div>
          </div>
          <div className={styles.metricValueRow}>
            <span className={styles.metricValue}>
              {kpis.infoPct}<span className={styles.metricUnit}>%</span>
            </span>
            <span className={`${styles.metricCaption} ${styles.captionOptimal}`}>Optimal</span>
          </div>
        </div>

        {/* Tuile 3 : Bavardage */}
        <div className={styles.metricCard}>
          <div className={styles.metricHeader}>
            <span className={styles.metricLabel}>Bavardage</span>
            <div className={`${styles.metricIconWrap} ${styles.iconBav}`}>
              <MessagesSquare size={16} />
            </div>
          </div>
          <div className={styles.metricValueRow}>
            <span className={styles.metricValue}>
              {kpis.bavPct}<span className={styles.metricUnit}>%</span>
            </span>
            <span className={`${styles.metricCaption} ${styles.captionModerate}`}>Modéré</span>
          </div>
        </div>

        {/* Tuile 4 : Bruit & Cris */}
        <div className={styles.metricCard}>
          <div className={styles.metricHeader}>
            <span className={styles.metricLabel}>Bruit & Cris</span>
            <div className={`${styles.metricIconWrap} ${styles.iconNoise}`}>
              <Volume2 size={16} />
            </div>
          </div>
          <div className={styles.metricValueRow}>
            <span className={styles.metricValue}>
              {kpis.noisePct}<span className={styles.metricUnit}>%</span>
            </span>
            <span className={styles.metricCaption}>
              {kpis.noisePeaks} pic{kpis.noisePeaks > 1 ? "s" : ""}
            </span>
          </div>
        </div>

        {/* Tuile 5 : Niveau Moyen */}
        <div className={styles.metricCard}>
          <div className={styles.metricHeader}>
            <span className={styles.metricLabel}>Niveau Moyen</span>
            <div className={`${styles.metricIconWrap} ${styles.iconAvg}`}>
              <Sliders size={16} />
            </div>
          </div>
          <div className={styles.metricValueRow}>
            <span className={styles.metricValue}>
              {kpis.avgDb}<span className={styles.metricUnit}> dB</span>
            </span>
            <span className={`${styles.metricCaption} ${styles.captionThreshold}`}>Seuil 45</span>
          </div>
        </div>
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
        {speakerNames.every((n) => (speakers[n]?.n_utterances ?? 0) === 0) && (
          <div style={{ gridColumn: "1 / -1", textAlign: "center", padding: "2rem", color: "var(--text-muted)" }}>
            <p style={{ fontSize: "1.1rem", marginBottom: "0.5rem" }}>Aucune donnée pour le moment</p>
            <p style={{ fontSize: "0.9rem" }}>Démarrez l'écoute et parlez : les cartes se rempliront ici.</p>
          </div>
        )}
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
      </section>

      {/* 6. Statistiques détaillées par durée */}
      <DurationStats />

      {/* 7. Journal des analyses récentes */}
      <ActivityLog />
    </div>
  );
};
