/**
 * Types des messages WebSocket — /ws/dashboard (serveur → client)
 *
 * Chaque message JSON a un champ `type` discriminant.
 */
import type { Utterance, SessionSnapshot, SessionStatus } from "./models";

// ---------------------------------------------------------------------------
//  Messages individuels
// ---------------------------------------------------------------------------

export interface WsUtteranceMessage {
  type: "utterance";
  data: Utterance;
}

export interface WsSnapshotMessage {
  type: "snapshot";
  data: SessionSnapshot;
}

export interface WsLiveMessage {
  type: "live";
  who: string;
  text: string;
}

export interface WsStatusMessage {
  type: "status";
  status: SessionStatus;
  message: string;
}

export interface WsErrorMessage {
  type: "error";
  message: string;
  detail: string;
}

// ---------------------------------------------------------------------------
//  Union discriminée
// ---------------------------------------------------------------------------

/** Tout message reçu sur /ws/dashboard. */
export type WsDashboardMessage =
  | WsUtteranceMessage
  | WsSnapshotMessage
  | WsLiveMessage
  | WsStatusMessage
  | WsErrorMessage;

/** Type du champ `type` (utile pour le switch). */
export type WsMessageType = WsDashboardMessage["type"];

