import React, { useState } from "react";
import { FileText, Download, ChevronDown } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { api } from "../../services/api";
import { StatusBadge } from "./StatusBadge";
import styles from "./ActivityLog.module.css";

export const ActivityLog: React.FC = () => {
  const history = useSessionStore((state) => state.history);
  const [showAll, setShowAll] = useState(false);

  // Trier du plus récent au plus ancien pour le journal
  const logEntries = [...history].reverse();
  const visible = showAll ? logEntries : logEntries.slice(0, 50);

  return (
    <div className={styles.logWrapper}>
      <div className={styles.headerRow}>
        <div className={styles.titleWrap}>
          <FileText size={18} className={styles.titleIcon} />
          <h3 className={styles.title}>Journal des analyses récentes</h3>
        </div>
        <a
          href={api.getCsvExportUrl()}
          download="rapport_seance.csv"
          className={styles.csvBtn}
        >
          <Download size={14} />
          <span>Exporter CSV</span>
        </a>
      </div>

      {logEntries.length === 0 ? (
        <div className={styles.empty}>
          <p>Aucune analyse enregistrée pour le moment.</p>
          <p style={{ fontSize: "0.85rem", opacity: 0.7 }}>
            Démarrez l'écoute et parlez : les phrases analysées apparaîtront ici.
          </p>
        </div>
      ) : (
        <>
          <div className={styles.tableScroll}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Heure</th>
                  <th>Personne</th>
                  <th>Niveau</th>
                  <th>Catégorie</th>
                  <th>Transcription</th>
                  <th>Termes du cours</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((u) => {
                  const date = new Date(u.timestamp * 1000);
                  const timeStr = date.toLocaleTimeString("fr-FR", {
                    hour: "2-digit",
                    minute: "2-digit",
                    second: "2-digit",
                  });

                  return (
                    <tr key={u.id}>
                      <td className={styles.timeCell}>{timeStr}</td>
                      <td className={styles.speakerCell}>
                        <strong>{u.speaker}</strong>
                      </td>
                      <td className={styles.dbCell}>{u.db_level.toFixed(0)} dB</td>
                      <td>
                        <StatusBadge label={u.label} />
                      </td>
                      <td className={styles.transcriptCell} dir="auto">
                        {u.transcript || "—"}
                      </td>
                      <td className={styles.noteCell} dir="auto">
                        {u.note ? <code>{u.note}</code> : "—"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {logEntries.length > 50 && (
            <button
              type="button"
              onClick={() => setShowAll((v) => !v)}
              style={{
                marginTop: "0.75rem",
                display: "inline-flex",
                alignItems: "center",
                gap: "0.4rem",
                background: "none",
                border: "1px solid var(--border-color)",
                borderRadius: "var(--radius-md)",
                padding: "0.4rem 0.8rem",
                cursor: "pointer",
                color: "var(--text-secondary)",
                fontSize: "0.85rem",
              }}
            >
              <ChevronDown size={14} style={{ transform: showAll ? "rotate(180deg)" : "none", transition: "transform 0.2s" }} />
              {showAll ? "Afficher moins" : `Afficher tout (${logEntries.length})`}
            </button>
          )}
        </>
      )}
    </div>
  );
};
