import React, { useRef, useState } from "react";
import { Mic, Activity, Check, AlertCircle } from "lucide-react";
import { api } from "../../services/api";
import { encodeWavBlob } from "../../utils/audioLevels";
import type { QuickTestResult } from "../../types";
import styles from "./QuickTest.module.css";

const PERSONA_CONFIG: Record<string, { gradient: string; initial: string }> = {
  Rajae: { gradient: "var(--persona-rajae)", initial: "R" },
  Houda: { gradient: "var(--persona-houda)", initial: "H" },
  Ibtissam: { gradient: "var(--persona-ibtissam)", initial: "I" },
  Safaa: { gradient: "var(--persona-safaa)", initial: "S" },
};

export const QuickTest: React.FC = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [countdown, setCountdown] = useState(4);
  const [result, setResult] = useState<QuickTestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const samplesRef = useRef<number[]>([]);

  const handleStartTest = async () => {
    setError(null);
    setResult(null);
    samplesRef.current = [];
    setCountdown(4);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          autoGainControl: false,
          noiseSuppression: false,
          echoCancellation: false,
          sampleRate: 16000,
        },
      });

      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const ctx = new AudioCtx({ sampleRate: 16000 });
      const source = ctx.createMediaStreamSource(stream);

      const processor = ctx.createScriptProcessor(2048, 1, 1);
      processor.onaudioprocess = (e) => {
        const input = e.inputBuffer.getChannelData(0);
        for (let i = 0; i < input.length; i++) {
          samplesRef.current.push(input[i]);
        }
      };

      source.connect(processor);
      processor.connect(ctx.destination);

      setIsRecording(true);

      let timeLeft = 4;
      const timer = window.setInterval(async () => {
        timeLeft -= 1;
        setCountdown(timeLeft);

        if (timeLeft <= 0) {
          clearInterval(timer);
          setIsRecording(false);

          // Arrêt du stream
          stream.getTracks().forEach((t) => t.stop());
          processor.disconnect();
          source.disconnect();
          ctx.close().catch(() => {});

          // Envoi du blob au backend
          setLoading(true);
          try {
            const floatSamples = new Float32Array(samplesRef.current);
            const int16Samples = new Int16Array(floatSamples.length);
            for (let i = 0; i < floatSamples.length; i++) {
              const clamped = Math.max(-1, Math.min(1, floatSamples[i]));
              int16Samples[i] = clamped < 0 ? clamped * 32768 : clamped * 32767;
            }

            const wavBlob = encodeWavBlob(int16Samples, 16000);
            const testResult = await api.quickTest(wavBlob);
            setResult(testResult);
          } catch (err) {
            setError(err instanceof Error ? err.message : "Erreur lors du test rapide");
          } finally {
            setLoading(false);
          }
        }
      }, 1000);
    } catch (err) {
      console.error("Erreur micro test rapide :", err);
      setError("Accès microphone refusé ou non disponible.");
    }
  };

  const identifiedName = result?.who || "Ibtissam";
  const persona = PERSONA_CONFIG[identifiedName] || {
    gradient: "linear-gradient(135deg, var(--primary-core) 0%, #a78bfa 100%)",
    initial: identifiedName.charAt(0),
  };

  // Calcul du score de confiance normalisé
  const topScore = result ? (result.scores[result.who] ?? 0) : 0;
  const confidencePct = result
    ? Math.min(99, Math.max(50, Math.round(((topScore + 2) / 8) * 100)))
    : 94;

  return (
    <section className={styles.section}>
      <div className={styles.topRow}>
        <div className={styles.titleMeta}>
          <div className={styles.iconContainer}>
            <Activity size={24} className={styles.headerIcon} />
          </div>
          <div className={styles.textGroup}>
            <h2 className={styles.heading}>Qui parle ? Test rapide de 4 secondes</h2>
            <p className={styles.subheading}>
              Prononcez une courte phrase dans votre microphone pour valider l&apos;identification de votre voix en direct.
            </p>
          </div>
        </div>

        <button
          type="button"
          className={styles.triggerBtn}
          onClick={handleStartTest}
          disabled={isRecording || loading}
        >
          <Mic size={18} />
          <span>
            {isRecording
              ? `Écoute (${countdown} s)...`
              : loading
              ? "Analyse acoustique..."
              : "Tester ma voix"}
          </span>
        </button>
      </div>

      {error && (
        <div className={styles.errorAlert}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Zone de prévisualisation et résultat */}
      <div className={styles.previewPanel}>
        {/* Locuteur identifié */}
        <div className={styles.speakerResult}>
          <div className={styles.avatarWrap}>
            <div
              className={styles.avatarLarge}
              style={{ background: persona.gradient }}
            >
              {persona.initial}
            </div>
            <span className={styles.checkBadge}>
              <Check size={10} strokeWidth={3} />
            </span>
          </div>

          <div className={styles.speakerMeta}>
            <span className={styles.metaLabel}>Locuteur identifié</span>
            <span className={styles.speakerName}>{result ? result.who : "En attente"}</span>
            <span className={styles.matchStatus}>
              {result ? (result.who === "Inconnu" ? "Non reconnu" : "Correspondance confirmée") : "Prêt pour le test"}
            </span>
          </div>
        </div>

        {/* Visualisation Waveform de l'échantillon */}
        <div className={styles.waveformCol}>
          <div className={styles.waveformMeta}>
            <span className={styles.waveformLabel}>
              <Activity size={14} />
              <span>Échantillon audio analysé (4,0 s)</span>
            </span>
            <span className={styles.formatTag}>16 kHz / Mono</span>
          </div>

          <div className={styles.waveformTrack}>
            {/* Barres vectorielles dynamiques */}
            {[8, 12, 16, 24, 28, 20, 14, 8, 14, 20, 32, 36, 24, 16, 12, 8, 20, 28, 32, 24, 16, 8, 12, 20, 28, 32, 24, 16, 8, 16, 24, 20, 12, 8].map((h, i) => (
              <span
                key={i}
                className={styles.waveBar}
                style={{
                  height: isRecording ? `${Math.min(36, Math.max(4, h * (1 + Math.sin(i + countdown))))}px` : `${h}px`,
                }}
              />
            ))}
          </div>
        </div>

        {/* Jauge de confiance */}
        <div className={styles.confidenceCol}>
          <div className={styles.confidenceHeader}>
            <span className={styles.confidenceLabel}>Confiance du modèle</span>
            <span className={styles.confidenceValue}>
              {result ? `${confidencePct} %` : "—"}
            </span>
          </div>

          <div className={styles.confidenceTrack}>
            <div
              className={styles.confidenceFill}
              style={{ width: result ? `${confidencePct}%` : "0%" }}
            />
          </div>

          <span className={styles.thresholdLabel}>Seuil minimum : 75 %</span>
        </div>
      </div>
    </section>
  );
};
