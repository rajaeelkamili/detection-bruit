import { requireOptionalNativeModule } from "expo";
import { PermissionsAndroid, Platform } from "react-native";
import { API_URL } from "./config";

declare const require: (name: string) => any;

type Sub = { remove: () => void };
type Native = {
  addErrorListener: (cb: (e: { message: string }) => void) => Sub;
  addFrameListener: (cb: (f: { pcmBase64: string; sampleRate: number }) => void) => Sub;
  requestPermission: () => Promise<string>;
  start: (opts: { sampleRate: number; frameDurationMs: number }) => Promise<unknown>;
  stop: () => Promise<unknown>;
};

// Le module du micro est natif : absent d'Expo Go (par exemple sur iPhone),
// présent dans l'application de développement Android.
// On vérifie d'abord sa présence avec requireOptionalNativeModule : importer
// "expo-stream-audio" directement lève une erreur en boucle dans Expo Go.
let native: Native | null | undefined;
function loadNative(): Native | null {
  if (native === undefined) {
    try {
      native = requireOptionalNativeModule("ExpoStreamAudio")
        ? (require("expo-stream-audio") as Native)
        : null;
    } catch {
      native = null;
    }
  }
  return native;
}
export const micAvailable = () => loadNative() !== null;

let ws: WebSocket | null = null;
let frameSub: Sub | null = null;
let errorSub: Sub | null = null;

const B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

function base64ToBuffer(b64: string): ArrayBuffer {
  const clean = b64.replace(/[^A-Za-z0-9+/]/g, "");
  const out = new Uint8Array(Math.floor((clean.length * 3) / 4));
  let o = 0;
  for (let i = 0; i < clean.length; i += 4) {
    const a = B64.indexOf(clean[i]);
    const b = B64.indexOf(clean[i + 1]);
    const c = i + 2 < clean.length ? B64.indexOf(clean[i + 2]) : -1;
    const d = i + 3 < clean.length ? B64.indexOf(clean[i + 3]) : -1;
    out[o++] = (a << 2) | (b >> 4);
    if (c >= 0) out[o++] = ((b & 15) << 4) | (c >> 2);
    if (d >= 0) out[o++] = ((c & 3) << 6) | d;
  }
  return out.buffer.slice(0, o) as ArrayBuffer;
}

export async function stopPhoneMic(): Promise<void> {
  frameSub?.remove();
  errorSub?.remove();
  frameSub = null;
  errorSub = null;
  if (ws) {
    ws.onclose = null;
    ws.onerror = null;
    try {
      ws.close();
    } catch {}
    ws = null;
  }
  try {
    await loadNative()?.stop();
  } catch {}
}

export async function startPhoneMic(onError: (message: string) => void): Promise<void> {
  const mic = loadNative();
  if (!mic) {
    throw new Error("Le micro du téléphone n'est pas disponible dans Expo Go : utilise l'application de développement (Android).");
  }
  await stopPhoneMic();

  let permission = await mic.requestPermission();
  if (Platform.OS === "android" && permission !== "granted") {
    const r = await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.RECORD_AUDIO);
    if (r === PermissionsAndroid.RESULTS.GRANTED) permission = "granted";
  }
  if (Platform.OS === "ios" && permission === "undetermined") permission = "granted";
  if (permission !== "granted") {
    throw new Error("Accès au micro refusé. Autorise le micro dans les réglages du téléphone.");
  }

  const socket = new WebSocket(API_URL.replace(/^http/, "ws") + "/ws/audio");
  socket.binaryType = "arraybuffer";
  await new Promise<void>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("Connexion audio impossible (délai dépassé).")), 5000);
    socket.onopen = () => {
      clearTimeout(timer);
      resolve();
    };
    socket.onerror = () => {
      clearTimeout(timer);
      reject(new Error("Connexion audio impossible. Vérifie l'adresse du backend."));
    };
  });
  socket.onclose = () => onError("La connexion audio avec le backend s'est fermée.");
  ws = socket;

  frameSub = mic.addFrameListener((frame) => {
    if (frame.sampleRate !== 16000) {
      onError(`Fréquence ${frame.sampleRate} Hz non prise en charge (16 000 Hz attendus).`);
      return;
    }
    if (ws && ws.readyState === 1) ws.send(base64ToBuffer(frame.pcmBase64));
  });
  errorSub = mic.addErrorListener((e) => onError(`Erreur micro : ${e.message}`));
  await mic.start({ sampleRate: 16000, frameDurationMs: 100 });
}