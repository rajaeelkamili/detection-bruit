import React, { useState } from "react";
import { Play, Square, Mic, AlertCircle } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { useAudioStream } from "../../hooks/useAudioStream";
import { api } from "../../services/api";
import styles from "./SessionControls.module.css";

export const SessionControls: React.FC = () => {
  const { status, setStatus } = useSessionStore();
  const { startStreaming, stopStreaming, isStreaming, errorMessage } = useAudioStream();

  const [loading, setLoading] = useState(false);

  const isRunning = status === "running";

  const handleStart = async () => {
    setLoading(true);
    try {
      await api.startSession("mic");
      setStatus("running");
      await startStreaming();
    } catch (err) {
      console.error("Erreur au démarrage de session :", err);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      if (isStreaming) {
        stopStreaming();
      }
      await api.stopSession();
      setStatus("stopped");
    } catch (err) {
      console.error("Erreur à l'arrêt de session :", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className={styles.controlBar}>
      <div className={styles.leftGroup}>
        <div className={styles.sourceLabelWrap}>
          <Mic size={18} className={styles.sourceIcon} />
          <span className={styles.sourceLabel}>Micro du PC</span>
        </div>
      </div>

      <div className={styles.rightGroup}>
        <div className={styles.streamBadge}>
          <span className={`${styles.streamDot} ${isRunning ? styles.dotActive : ""}`} />
          <span className={styles.streamText}>
            {isRunning ? "Flux audio actif" : "Flux inactif"}
          </span>
        </div>

        {!isRunning ? (
          <button
            type="button"
            className={styles.btnStart}
            onClick={handleStart}
            disabled={loading}
          >
            <Play size={20} fill="currentColor" />
            <span>Démarrer l'écoute</span>
          </button>
        ) : (
          <button
            type="button"
            className={styles.btnStop}
            onClick={handleStop}
            disabled={loading}
          >
            <Square size={18} fill="currentColor" />
            <span>Arrêter l'écoute</span>
          </button>
        )}
      </div>

      {errorMessage && (
        <div className={styles.errorAlert}>
          <AlertCircle size={16} />
          <span>{errorMessage}</span>
        </div>
      )}
    </section>
  );
};
