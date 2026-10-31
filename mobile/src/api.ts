import { API_URL } from "./config";
import type { Snapshot, Speaker } from "./types";

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const res = await fetch(API_URL + path, {
      ...init,
      signal: ctrl.signal,
      headers: { "Content-Type": "application/json" },
    });
    if (!res.ok) throw new Error(`Le backend a répondu avec l'erreur ${res.status}`);
    return (await res.json()) as T;
  } catch (e) {
    const err = e as Error;
    if (err.name === "AbortError") throw new Error("Le backend ne répond pas (délai dépassé).");
    if (err.name === "TypeError") {
      throw new Error("Backend injoignable. Vérifie l'adresse, le Wi-Fi et le pare-feu.");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  snapshot: () => call<Snapshot>("/api/session/snapshot"),
  speakers: () => call<Speaker[]>("/api/speakers"),
  start: (mode: "demo" | "mic") =>
    call("/api/session/start", { method: "POST", body: JSON.stringify({ mode }) }),
  stop: () => call("/api/session/stop", { method: "POST" }),
};
