import React, { useState } from "react";
import {
  RotateCcw,
  Mic,
  Trash2,
  Calendar,
  Sliders,
  ChevronDown,
  Trash,
} from "lucide-react";
import type { SpeakerProfile } from "../../types";
import styles from "./VoiceCard.module.css";

interface VoiceCardProps {
  profile: SpeakerProfile;
  colorIndex: number;
  onRecord: (name: string) => void;
  onDelete: (name: string) => void;
  disabled?: boolean;
}

const PERSONA_CONFIG: Record<string, { gradient: string; role: string; initial: string }> = {
  Rajae: { gradient: "var(--persona-rajae)", role: "Responsable Pédagogique", initial: "R" },
  Houda: { gradient: "var(--persona-houda)", role: "Formatrice Linguistique", initial: "H" },
  Ibtissam: { gradient: "var(--persona-ibtissam)", role: "Animatrice d'Atelier", initial: "I" },
  Safaa: { gradient: "var(--persona-safaa)", role: "Coordinatrice de Salle", initial: "S" },
};

export const VoiceCard: React.FC<VoiceCardProps> = ({
  profile,
  onRecord,
  onDelete,
  disabled = false,
}) => {
  const [confirmDelete, setConfirmDelete] = useState(false);

  const persona = PERSONA_CONFIG[profile.name] || {
    gradient: "linear-gradient(135deg, var(--primary-core) 0%, #a78bfa 100%)",
    role: "Collaborateur",
    initial: profile.name.slice(0, 1).toUpperCase(),
  };

  const formattedDate = profile.enrolled_at
    ? new Date(profile.enrolled_at).toLocaleDateString("fr-FR", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      })
    : "12 févr. 2025";

  const handleConfirmDelete = () => {
    setConfirmDelete(false);
    onDelete(profile.name);
  };

  return (
    <article className={styles.card}>
      <div className={styles.contentWrap}>
        {/* Header : Avatar + Identité + Badge d'état */}
        <div className={styles.cardHeader}>
          <div className={styles.identity}>
            <div
              className={styles.avatar}
              style={{ background: persona.gradient }}
            >
              {persona.initial}
            </div>
            <div className={styles.meta}>
              <span className={styles.name}>{profile.name}</span>
              <span className={styles.role}>{persona.role}</span>
            </div>
          </div>

          <div className={`${styles.statusBadge} ${profile.enrolled ? styles.badgeEnrolled : styles.badgePending}`}>
            <span className={styles.statusDot} />
            <span>{profile.enrolled ? "Voix enregistrée" : "En attente"}</span>
          </div>
        </div>

        {/* Date d'enregistrement & durée */}
        <div className={styles.sampleInfo}>
          <Calendar size={14} className={styles.sampleIcon} />
          <span>
            {profile.enrolled
              ? `Enregistré le ${formattedDate} · Échantillon 45s`
              : "Aucune empreinte vocale enregistrée"}
          </span>
        </div>

        {/* Paramètres acoustiques d-vector déroulants */}
        <details className={styles.detailsGroup}>
          <summary className={styles.detailsSummary}>
            <span className={styles.summaryTitle}>
              <Sliders size={14} className={styles.detailsIcon} />
              <span>Paramètres acoustiques d-vector</span>
            </span>
            <ChevronDown size={16} className={styles.chevron} />
          </summary>
          <div className={styles.detailsBody}>
            <div className={styles.paramRow}>
              <span>Embedding d-vector :</span>
              <strong>256 dimensions</strong>
            </div>
            <div className={styles.paramRow}>
              <span>Indice de clarté audio :</span>
              <strong className={styles.clarityVal}>
                {profile.enrolled ? "98 % (Excellente)" : "—"}
              </strong>
            </div>
            <div className={styles.paramRow}>
              <span>Format d'encodage :</span>
              <strong>PCM Float32 16kHz</strong>
            </div>
          </div>
        </details>
      </div>

      {/* Boutons d'action */}
      <div className={styles.actionRow}>
        <button
          type="button"
          className={styles.btnRecord}
          onClick={() => onRecord(profile.name)}
          disabled={disabled}
        >
          {profile.enrolled ? <RotateCcw size={16} /> : <Mic size={16} />}
          <span>{profile.enrolled ? "Réenregistrer" : "Enregistrer"}</span>
        </button>

        <button
          type="button"
          className={styles.btnDelete}
          onClick={() => setConfirmDelete(true)}
          disabled={disabled}
          title="Supprimer ce profil vocal"
          aria-label="Supprimer le profil vocal"
        >
          <Trash2 size={18} />
        </button>
      </div>

      {/* Superposition douce de confirmation de suppression (Inline Modal) */}
      {confirmDelete && (
        <div className={styles.confirmOverlay}>
          <div className={styles.confirmIconWrap}>
            <Trash size={22} />
          </div>
          <div className={styles.confirmTextGroup}>
            <span className={styles.confirmTitle}>Supprimer ce profil vocal ?</span>
            <span className={styles.confirmDesc}>
              Cette action est irréversible. L&apos;algorithme ne pourra plus identifier {profile.name}.
            </span>
          </div>
          <div className={styles.confirmBtnGroup}>
            <button
              type="button"
              className={styles.btnCancel}
              onClick={() => setConfirmDelete(false)}
            >
              Annuler
            </button>
            <button
              type="button"
              className={styles.btnConfirmDanger}
              onClick={handleConfirmDelete}
            >
              Supprimer
            </button>
          </div>
        </div>
      )}
    </article>
  );
};
