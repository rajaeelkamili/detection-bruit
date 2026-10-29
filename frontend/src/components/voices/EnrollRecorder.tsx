import React, { useEffect, useRef, useState } from "react";
import { Mic, X, CheckCircle2, AlertTriangle, CircleDot } from "lucide-react";
import { api } from "../../services/api";
import { encodeWavBlob, calculateLiveDb } from "../../utils/audioLevels";
import type { EnrollResult } from "../../types";
import styles from "./EnrollRecorder.module.css";

interface EnrollRecorderProps {
  speakerName: string;
  onClose: () => void;
  onEnrolled: () => void;
}

const SCRIPTS = [
  {
    lang: "Français",
    text: "Bonjour, aujourd'hui je vous présente notre projet de détection de bruit. Le système écoute le micro, mesure le niveau sonore et reconnaît qui est en train de parler.",
  },
  {
    lang: "Darija",
    text: "واخا، دابا غادي نشرح ليكم المشروع ديالنا. السيستيم كيسمع الصوت، كيقيس الضجيج، وكيعرف شكون هو لي كيهضر.",
  },
  {
    lang: "Arabe",
    text: "نحن نعمل على مشروع لقياس مستوى الضجيج وتحديد المتحدث داخل المجموعة.",
  },
  {
    lang: "Libre",
    text: "Racontez ce que vous avez fait aujourd'hui, avec vos propres mots, un peu plus doucement puis un peu plus fort.",
  },
];

export const EnrollRecorder: React.FC<EnrollRecorderProps> = ({
  speakerName,
  onClose,
  onEnrolled,
}) => {
  const [duration, setDuration] = useState(25);
  const [remaining, setRemaining] = useState(25);
  const [isRecording, setIsRecording] = useState(false);
  const [liveDb, setLiveDb] = useState(0);
  const [enrollResult, setEnrollResult] = useState<EnrollResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);

  const audioContextRef = useRef<AudioContext | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const samplesRef = useRef<number[]>([]);
  const timerRef = useRef<number | null>(null);
  const animFrameRef = useRef<number | null>(null);

  // Nettoyage au démontage
  useEffect(() => {
    return () => {
      cleanupAudio();
    };
  }, []);

  const cleanupAudio = () => {
    if (timerRef.current !== null) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (animFrameRef.current !== null) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
    if (audioContextRef.current && audioContextRef.current.state !== "closed") {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
  };

  const startRecording = async () => {
    setError(null);
    setEnrollResult(null);
    samplesRef.current = [];
    setRemaining(duration);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          autoGainControl: false,
          noiseSuppression: false,
          echoCancellation: false,
          sampleRate: 16000,
        },
      });

      mediaStreamRef.current = stream;
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const ctx = new AudioCtx({ sampleRate: 16000 });
      audioContextRef.current = ctx;

      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 1024;
      source.connect(analyser);

      const processor = ctx.createScriptProcessor(2048, 1, 1);
      processor.onaudioprocess = (e) => {
        const inputData = e.inputBuffer.getChannelData(0);
        for (let i = 0; i < inputData.length; i++) {
          samplesRef.current.push(inputData[i]);
        }
      };

      analyser.connect(processor);
      processor.connect(ctx.destination);

      // Boucle dB live
      const buffer = new Float32Array(analyser.fftSize);
      const updateDb = () => {
        analyser.getFloatTimeDomainData(buffer);
        setLiveDb(calculateLiveDb(buffer));
        animFrameRef.current = requestAnimationFrame(updateDb);
      };
      animFrameRef.current = requestAnimationFrame(updateDb);

      setIsRecording(true);

      // Compte à rebours
      let timeLeft = duration;
      timerRef.current = window.setInterval(() => {
        timeLeft -= 1;
        setRemaining(timeLeft);

        if (timeLeft <= 0) {
          stopAndEnroll();
        }
      }, 1000);
    } catch (err) {
      console.error("Erreur micro pour l'enrôlement :", err);
      setError("Accès microphone refusé ou impossible");
      cleanupAudio();
    }
  };

  const stopAndEnroll = async () => {
    setIsRecording(false);
    cleanupAudio();
    setIsProcessing(true);

    try {
      const floatSamples = new Float32Array(samplesRef.current);
      if (floatSamples.length === 0) {
        throw new Error("Aucun échantillon audio enregistré");
      }

      // Conversion float32 -> Int16
      const int16Samples = new Int16Array(floatSamples.length);
      for (let i = 0; i < floatSamples.length; i++) {
        const clamped = Math.max(-1, Math.min(1, floatSamples[i]));
        int16Samples[i] = clamped < 0 ? clamped * 32768 : clamped * 32767;
      }

      // Encodage WAV
      const wavBlob = encodeWavBlob(int16Samples, 16000);

      // Envoi POST multipart
      const res = await api.enrollSpeaker(speakerName, wavBlob);
      setEnrollResult(res);
      onEnrolled();
    } catch (err) {
      console.error("Erreur lors de l'enrôlement :", err);
      setError(err instanceof Error ? err.message : "Erreur enrôlement");
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className={styles.modalOverlay}>
      <div className={styles.modalContent}>
        <div className={styles.header}>
          <div className={styles.titleWrap}>
            <Mic size={20} className={styles.micIcon} />
            <h3 className={styles.modalTitle}>Enregistrement vocal : {speakerName}</h3>
          </div>
          <button className={styles.closeBtn} onClick={onClose} disabled={isRecording} aria-label="Fermer">
            <X size={18} />
          </button>
        </div>

        {!enrollResult ? (
          <>
            <div className={styles.settingsRow}>
              <label className={styles.durationLabel}>
                <span>Durée d&apos;enregistrement : <strong>{duration} s</strong></span>
                <input
                  type="range"
                  min={15}
                  max={45}
                  value={duration}
                  disabled={isRecording}
                  onChange={(e) => {
                    const val = Number(e.target.value);
                    setDuration(val);
                    setRemaining(val);
                  }}
                  className={styles.slider}
                />
              </label>
            </div>

            <div className={styles.recordingArea}>
              <div className={styles.timerCircle}>
                <span className={styles.timerNum}>{remaining}</span>
                <span className={styles.timerSec}>secondes</span>
              </div>

              {isRecording && (
                <div className={styles.levelMeter}>
                  <div
                    className={styles.levelBar}
                    style={{
                      width: `${Math.min(100, Math.max(0, (liveDb / 100) * 100))}%`,
                    }}
                  />
                  <span className={styles.levelText}>{liveDb.toFixed(0)} dB</span>
                </div>
              )}
            </div>

            <div className={styles.scriptSection}>
              <h4 className={styles.scriptTitle}>Texte suggéré à lire à haute voix :</h4>
              <div className={styles.scriptList}>
                {SCRIPTS.map((s) => (
                  <div key={s.lang} className={styles.scriptItem}>
                    <strong className={styles.scriptLang}>{s.lang} :</strong> <span dir="auto">{s.text}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className={styles.footerActions}>
              {!isRecording ? (
                <button
                  type="button"
                  className={styles.startBtn}
                  onClick={startRecording}
                  disabled={isProcessing}
                >
                  <CircleDot size={18} />
                  <span>{isProcessing ? "Traitement en cours..." : "Commencer l'enregistrement"}</span>
                </button>
              ) : (
                <button type="button" className={styles.stopBtn} onClick={stopAndEnroll}>
                  Terminer maintenant
                </button>
              )}
            </div>
          </>
        ) : (
          <div className={styles.resultArea}>
            <div className={styles.successIconWrap}>
              <CheckCircle2 size={40} className={styles.successIcon} />
            </div>
            <h4 className={styles.resultTitle}>Voix de {enrollResult.name} enregistrée avec succès !</h4>
            <p className={styles.resultDetails}>
              Qualité : <strong>{enrollResult.quality}</strong> · Moteur : {enrollResult.engine} · Niveau :{" "}
              {enrollResult.db} dB
            </p>
            {enrollResult.warnings.length > 0 && (
              <div className={styles.warnings}>
                {enrollResult.warnings.map((w, idx) => (
                  <p key={idx} className={styles.warningItem}>
                    <AlertTriangle size={14} />
                    <span>{w}</span>
                  </p>
                ))}
              </div>
            )}
            <button type="button" className={styles.startBtn} onClick={onClose}>
              Terminer et fermer
            </button>
          </div>
        )}

        {error && (
          <div className={styles.errorMessage}>
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}
      </div>
    </div>
  );
};
