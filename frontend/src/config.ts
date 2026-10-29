/**
 * Configuration globale du client frontend.
 *
 * Dérive automatiquement les URLs WebSocket de VITE_API_URL :
 *   http://localhost:8000  -> ws://localhost:8000/ws/...
 *   https://api.domain.com -> wss://api.domain.com/ws/...
 */

const rawApiUrl = (import.meta.env.VITE_API_URL as string | undefined) || "http://localhost:8000";
export const API_BASE_URL = rawApiUrl.replace(/\/$/, "");

export const IS_MOCK_ENV = (import.meta.env.VITE_USE_MOCK as string | undefined) === "true";

export function getWebSocketUrl(path: "/ws/audio" | "/ws/dashboard"): string {
  const wsProtocol = API_BASE_URL.startsWith("https://") ? "wss://" : "ws://";
  const host = API_BASE_URL.replace(/^https?:\/\//, "");
  return `${wsProtocol}${host}${path}`;
}

