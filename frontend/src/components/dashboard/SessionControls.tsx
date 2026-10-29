import React, { useRef, useState } from "react";
import { Play, Square, Mic, UploadCloud, AlertCircle } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { useAudioStream } from "../../hooks/useAudioStream";
import { api } from "../../services/api";
import styles from "./SessionControls.module.css";

export const SessionControls: React.FC = () => {
  const { status, setStatus } = useSessionStore();
  const { startStreaming, stopStreaming, isStreaming, errorMessage } = useAudioStream();

  const [selectedMode, setSelectedMode] = useState<"mic" | "demo">("mic");
  const [loading, setLoading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const isRunning = status === "running";

  const handleStart = async () => {
    setLoading(true);
    try {
      if (selectedMode === "mic") {
        await api.startSession("mic");
        setStatus("running");
        await startStreaming();
      } else {
        await api.startSession("demo");
        setStatus("running");
      }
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

  const handleDemoWavUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      setLoading(true);
      await api.uploadDemoWav(file);
      setStatus("running");
    } catch (err) {
      console.error("Erreur upload WAV démo :", err);
    } finally {
      setLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  return (
    <section className={styles.controlBar}>
      <div className={styles.leftGroup}>
        <div className={styles.sourceLabelWrap}>
          <Mic size={18} className={styles.sourceIcon} />
          <span className={styles.sourceLabel}>Source :</span>
        </div>

        {/* Pilules segmentées */}
        <div className={styles.segmentedControl} role="group" aria-label="Choix de la source audio">
          <button
            type="button"
            className={`${styles.segmentBtn} ${selectedMode === "mic" ? styles.segmentActive : ""}`}
            onClick={() => setSelectedMode("mic")}
            disabled={isRunning}
          >
            Micro PC
          </button>
          <button
            type="button"
            className={`${styles.segmentBtn} ${selectedMode === "demo" ? styles.segmentActive : ""}`}
            onClick={() => setSelectedMode("demo")}
            disabled={isRunning}
          >
            Simulation
          </button>
        </div>

        {selectedMode === "demo" && (
          <div className={styles.wavUploadWrap}>
            <input
              type="file"
              ref={fileInputRef}
              accept=".wav"
              style={{ display: "none" }}
              onChange={handleDemoWavUpload}
            />
            <button
              type="button"
              className={styles.uploadBtn}
              onClick={() => fileInputRef.current?.click()}
              title="Charger un fichier audio WAV de test"
              disabled={isRunning}
            >
              <UploadCloud size={16} />
              <span>Fichier WAV</span>
            </button>
          </div>
        )}
      </div>

      <div className={styles.rightGroup}>
        {/* Statut du flux en direct */}
        <div className={styles.streamBadge}>
          <span className={`${styles.streamDot} ${isRunning ? styles.dotActive : ""}`} />
          <span className={styles.streamText}>
            {isRunning ? (selectedMode === "demo" ? "Simulation en cours" : "Flux audio actif") : "Flux inactif"}
          </span>
        </div>

        {/* Bouton principal CTA */}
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
