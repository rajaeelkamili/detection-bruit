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

/**
 * Jeton d'API optionnel : à définir (VITE_API_TOKEN dans frontend/.env.local) seulement si
 * le backend est lancé avec SOUNDSCOPE_API_TOKEN. Vide = pas de jeton.
 */
export const API_TOKEN = ((import.meta.env.VITE_API_TOKEN as string | undefined) || "").trim();

/** En-têtes à ajouter à chaque requête HTTP (le jeton, s'il y en a un). */
export function authHeaders(): Record<string, string> {
  return API_TOKEN ? { "x-api-token": API_TOKEN } : {};
}

export function getWebSocketUrl(path: "/ws/audio" | "/ws/dashboard"): string {
  const wsProtocol = API_BASE_URL.startsWith("https://") ? "wss://" : "ws://";
  const host = API_BASE_URL.replace(/^https?:\/\//, "");
  // Un navigateur ne peut pas ajouter d'en-tête à un WebSocket : le jeton passe dans l'adresse.
  const query = API_TOKEN ? `?token=${encodeURIComponent(API_TOKEN)}` : "";
  return `${wsProtocol}${host}${path}${query}`;
}

