/**
 * Zones acoustiques partagées par le tableau de bord et le mode scène.
 * Une seule source de vérité pour les seuils et les couleurs.
 */

export type AcousticZoneKey = "inactive" | "calm" | "dialogue" | "noisy" | "scream";

export interface AcousticZone {
  key: AcousticZoneKey;
  label: string;
  min: number;
  max: number;
  color: string;
  description: string;
}

export const ACOUSTIC_ZONES: Record<AcousticZoneKey, AcousticZone> = {
  inactive: {
    key: "inactive",
    label: "Inactif",
    min: 0,
    max: 0,
    color: "#818cf8",
    description: "Aucune mesure pour le moment.",
  },
  calm: {
    key: "calm",
    label: "Calme",
    min: 0,
    max: 50,
    color: "#10b981",
    description: "Ambiance propice au travail et à la concentration.",
  },
  dialogue: {
    key: "dialogue",
    label: "Dialogue",
    min: 50,
    max: 65,
    color: "#3b82f6",
    description: "Échanges équilibrés, la parole circule.",
  },
  noisy: {
    key: "noisy",
    label: "Bruyant",
    min: 65,
    max: 78,
    color: "#f59e0b",
    description: "L'attention commence à se disperser.",
  },
  scream: {
    key: "scream",
    label: "Cris",
    min: 78,
    max: 120,
    color: "#ef4444",
    description: "Niveau critique : une pause est recommandée.",
  },
};

export function getAcousticZone(db: number, isRunning: boolean): AcousticZone {
  if (!isRunning || db <= 0) return ACOUSTIC_ZONES.inactive;
  if (db < 50) return ACOUSTIC_ZONES.calm;
  if (db <= 65) return ACOUSTIC_ZONES.dialogue;
  if (db <= 78) return ACOUSTIC_ZONES.noisy;
  return ACOUSTIC_ZONES.scream;
}

export const ACOUSTIC_SCALE: AcousticZone[] = [
  ACOUSTIC_ZONES.calm,
  ACOUSTIC_ZONES.dialogue,
  ACOUSTIC_ZONES.noisy,
  ACOUSTIC_ZONES.scream,
];
