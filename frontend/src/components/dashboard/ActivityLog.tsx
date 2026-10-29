import React from "react";
import { FileText, Download } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { api } from "../../services/api";
import { StatusBadge } from "./StatusBadge";
import styles from "./ActivityLog.module.css";

export const ActivityLog: React.FC = () => {
  const history = useSessionStore((state) => state.history);

  // Trier du plus récent au plus ancien pour le journal
  const logEntries = [...history].reverse().slice(0, 50);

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
        </div>
      ) : (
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
              {logEntries.map((u) => {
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
      )}
    </div>
  );
};
