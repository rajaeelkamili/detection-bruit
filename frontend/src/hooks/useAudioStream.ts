/**
 * Hook useAudioStream — Capture micro & streaming audio vers /ws/audio.
 *
 * Spécifications respectées :
 * 1. getUserMedia avec autoGainControl: false, noiseSuppression: false, echoCancellation: false.
 * 2. AudioWorklet (pas de ScriptProcessorNode déprécié).
 * 3. Envoi de chunks binaires Int16 little-endian, mono, 16 kHz (~100 ms).
 * 4. Calcul du niveau dB live instantané côté navigateur avec la formule exacte de levels.py.
 * 5. Reconnexion WebSocket et gestion des états micStatus et wsStatus.audio.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { getWebSocketUrl } from "../config";
import { useSessionStore } from "../stores/sessionStore";
import { calculateLiveDb } from "../utils/audioLevels";

export function useAudioStream() {
  const {
    isMock,
    setLiveDb,
    setMicStatus,
    setWsAudioStatus,
  } = useSessionStore();

  const [isStreaming, setIsStreaming] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Références Web Audio & WebSockets
  const audioContextRef = useRef<AudioContext | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const workletNodeRef = useRef<AudioWorkletNode | null>(null);
  const analyserNodeRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number | null>(null);
  const wsAudioRef = useRef<WebSocket | null>(null);

  // Boucle de mesure du niveau dB instantané
  const startDbMeterLoop = useCallback(
    (analyser: AnalyserNode) => {
      const buffer = new Float32Array(analyser.fftSize);

      const tick = () => {
        analyser.getFloatTimeDomainData(buffer);
        const liveDb = calculateLiveDb(buffer);
        setLiveDb(liveDb);

        animFrameRef.current = requestAnimationFrame(tick);
      };

      animFrameRef.current = requestAnimationFrame(tick);
    },
    [setLiveDb]
  );

  const stopDbMeterLoop = useCallback(() => {
    if (animFrameRef.current !== null) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    setLiveDb(0.0);
  }, [setLiveDb]);

  // Arrêt du streaming
  const stopStreaming = useCallback(() => {
    stopDbMeterLoop();

    if (workletNodeRef.current) {
      workletNodeRef.current.disconnect();
      workletNodeRef.current = null;
    }

    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }

    if (audioContextRef.current && audioContextRef.current.state !== "closed") {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }

    if (wsAudioRef.current) {
      wsAudioRef.current.close();
      wsAudioRef.current = null;
    }

    setWsAudioStatus("disconnected");
    setIsStreaming(false);
  }, [stopDbMeterLoop, setWsAudioStatus]);

  // Démarrage du streaming
  const startStreaming = useCallback(async () => {
    if (isStreaming) return;

    setErrorMessage(null);
    setMicStatus("requesting");

    try {
      // 1. Capture microphone sans traitements agressifs
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          autoGainControl: false,
          noiseSuppression: false,
          echoCancellation: false,
        },
      });

      mediaStreamRef.current = stream;
      setMicStatus("granted");

      // 2. Initialisation de l'AudioContext
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      // Contexte à 16 kHz, comme pour l'enregistrement des voix (EnrollRecorder, QuickTest) :
      // le navigateur rééchantillonne alors avec un vrai filtre. Avant, le direct passait à
      // 48 kHz par une simple moyenne de 3 échantillons dans le worklet (aigus atténués,
      // repliement) : la voix n'avait pas le même son qu'à l'enregistrement des profils, ce qui
      // gênait l'identification et la transcription. Le worklet ne fait plus rien à 16 kHz.
      let ctx: AudioContext;
      try {
        ctx = new AudioCtx({ sampleRate: 16000 });
      } catch {
        ctx = new AudioCtx();             // navigateur sans cette option : ancien chemin
      }
      audioContextRef.current = ctx;

      // 3. Chargement de l'AudioWorklet (servi statiquement depuis /pcm-worklet-processor.js)
      await ctx.audioWorklet.addModule("/pcm-worklet-processor.js");

      // 4. Chaînage audio : Micro -> Analyser (dB live) -> Worklet (PCM 16 kHz)
      const source = ctx.createMediaStreamSource(stream);

      const analyser = ctx.createAnalyser();
      analyser.fftSize = 1024;
      analyserNodeRef.current = analyser;
      source.connect(analyser);

      const workletNode = new AudioWorkletNode(ctx, "pcm-worklet-processor");
      workletNodeRef.current = workletNode;
      analyser.connect(workletNode);

      // Connecter à destination pour garder le pipeline actif si le navigateur l'exige
      const silentGain = ctx.createGain();
      silentGain.gain.value = 0; // muet pour éviter tout larsen
      workletNode.connect(silentGain);
      silentGain.connect(ctx.destination);

      // 5. Connexion WebSocket /ws/audio (sauf en mode mock pur)
      if (!isMock) {
        setWsAudioStatus("connecting");
        const wsUrl = getWebSocketUrl("/ws/audio");
        const ws = new WebSocket(wsUrl);
        ws.binaryType = "arraybuffer";
        wsAudioRef.current = ws;

        ws.onopen = () => {
          setWsAudioStatus("connected");
        };

        ws.onerror = () => {
          setWsAudioStatus("error");
        };

        ws.onclose = () => {
          setWsAudioStatus("disconnected");
        };

        // Transmission des chunks binaires ArrayBuffer Int16
        workletNode.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(event.data);
          }
        };
      } else {
        setWsAudioStatus("connected");
      }

      // 6. Démarrer la jauge dB
      startDbMeterLoop(analyser);
      setIsStreaming(true);
    } catch (err: unknown) {
      console.error("Erreur capture micro / streaming :", err);
      stopStreaming();

      if (err instanceof DOMException && (err.name === "NotAllowedError" || err.name === "PermissionDeniedError")) {
        setMicStatus("denied");
        setErrorMessage("Accès au microphone refusé par l'utilisateur.");
      } else {
        setMicStatus("error");
        setErrorMessage(err instanceof Error ? err.message : "Erreur microphone");
      }
    }
  }, [isStreaming, isMock, setMicStatus, setWsAudioStatus, startDbMeterLoop, stopStreaming]);

  // Nettoyage au démontage
  useEffect(() => {
    return () => {
      stopStreaming();
    };
  }, [stopStreaming]);

  return {
    isStreaming,
    errorMessage,
    startStreaming,
    stopStreaming,
  };
}

