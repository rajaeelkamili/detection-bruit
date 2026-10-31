/**
 * Hook useWebSocket — Connexion au canal /ws/dashboard (serveur -> client).
 *
 * Fonctionnalités :
 * - Reconnexion automatique avec backoff exponentiel (1 s -> max 30 s).
 * - Réception des messages JSON typés : snapshot, utterance, status, error.
 * - Dispatch automatique dans sessionStore.
 * - En mode MOCK : simulation d'un flux périodique pour valider l'UI sans backend.
 */
import { useEffect, useRef } from "react";
import { getWebSocketUrl } from "../config";
import { useSessionStore } from "../stores/sessionStore";
import type { WsDashboardMessage } from "../types";

export function useWebSocket() {
  const {
    isMock,
    applySnapshot,
    addUtterance,
    setStatus,
    setWsDashboardStatus,
    setBackendReachable,
    setLive,
    simulateMockTick,
  } = useSessionStore();

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);
  const backoffRef = useRef<number>(1000);
  const isComponentMounted = useRef<boolean>(true);

  useEffect(() => {
    isComponentMounted.current = true;

    // Si le mode MOCK est actif, on simule l'arrivée périodique d'utterances
    if (isMock) {
      setWsDashboardStatus("connected");
      setBackendReachable(true);

      const mockInterval = window.setInterval(() => {
        simulateMockTick();
      }, 2500);

      return () => {
        window.clearInterval(mockInterval);
        setWsDashboardStatus("disconnected");
      };
    }

    // Connexion WebSocket réelle
    function connect() {
      if (!isComponentMounted.current) return;

      const url = getWebSocketUrl("/ws/dashboard");
      setWsDashboardStatus("connecting");

      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!isComponentMounted.current) return;
        setWsDashboardStatus("connected");
        setBackendReachable(true);
        backoffRef.current = 1000; // Réinitialiser le backoff
      };

      ws.onmessage = (event) => {
        if (!isComponentMounted.current) return;
        try {
          const msg = JSON.parse(event.data) as WsDashboardMessage;
          switch (msg.type) {
            case "snapshot":
              applySnapshot(msg.data);
              break;
            case "utterance":
              addUtterance(msg.data);
              break;
            case "live":
              setLive(msg.text ? { who: msg.who, text: msg.text } : null);
              break;
            case "status":
              setStatus(msg.status);
              break;
            case "error":
              console.error("[WS Dashboard Error]", msg.message, msg.detail);
              break;
          }
        } catch (e) {
          console.error("Échec du décodage JSON sur /ws/dashboard", e);
        }
      };

      ws.onerror = () => {
        if (!isComponentMounted.current) return;
        setWsDashboardStatus("error");
      };

      ws.onclose = () => {
        if (!isComponentMounted.current) return;
        setWsDashboardStatus("disconnected");
        wsRef.current = null;

        // Reconnexion avec backoff exponentiel
        const delay = backoffRef.current;
        backoffRef.current = Math.min(backoffRef.current * 1.5, 30000);

        reconnectTimeoutRef.current = window.setTimeout(() => {
          connect();
        }, delay);
      };
    }

    connect();

    return () => {
      isComponentMounted.current = false;
      if (reconnectTimeoutRef.current) {
        window.clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      setWsDashboardStatus("disconnected");
    };
  }, [
    isMock,
    applySnapshot,
    addUtterance,
    setStatus,
    setWsDashboardStatus,
    setBackendReachable,
    setLive,
    simulateMockTick,
  ]);
}

