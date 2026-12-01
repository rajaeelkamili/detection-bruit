import React, { useEffect, useState } from "react";
import { Sparkles, Download, FileText } from "lucide-react";
import { api } from "../services/api";
import type { InsightsResult } from "../types";
import { AutoAnalysis } from "../components/insights/AutoAnalysis";
import { KeyPhrases } from "../components/insights/KeyPhrases";
import { SpeakingTime } from "../components/insights/SpeakingTime";
import { LlmSummary } from "../components/insights/LlmSummary";
import { EmptyState } from "../components/ui/EmptyState";
import styles from "./InsightsPage.module.css";

export const InsightsPage: React.FC = () => {
  const [insights, setInsights] = useState<InsightsResult | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchInsights = async () => {
    try {
      setLoading(true);
      const res = await api.getInsights();
      setInsights(res);
    } catch (err) {
      console.error("Erreur récupération analyse IA :", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInsights();
  }, []);

  return (
    <div className={styles.page}>
      {/* En-tête de section Bento */}
      <section className={styles.headerSection}>
        <div className={styles.headerTitleGroup}>
          <div className={styles.headerIconWrap}>
            <Sparkles size={24} />
          </div>
          <div className={styles.headerText}>
            <h1 className={styles.heading}>Analyse IA de la séance</h1>
            <p className={styles.subheading}>
              Sujet, vocabulaire récurrent, temps de parole, phrases clés et synthèse
            </p>
          </div>
        </div>

        <div className={styles.downloadGroup}>
          <a
            href={api.getMarkdownExportUrl()}
            download="resume_seance.md"
            className={styles.downloadBtn}
          >
            <Download size={18} />
            <span>Résumé (.md)</span>
          </a>
          {/* Rapport complet : chiffres clés, graphiques, résumé IA et transcription.
              Le résumé IA peut prendre quelques secondes à générer. */}
          <a
            href={api.getPdfExportUrl()}
            download
            className={`${styles.downloadBtn} ${styles.primaryBtn}`}
            title="Statistiques par personne, graphiques, résumé IA et transcription"
          >
            <FileText size={18} />
            <span>Rapport PDF</span>
          </a>
        </div>
      </section>

      {loading && !insights ? (
        <div className={styles.loadingCard}>
          <p>Calcul et extraction de l&apos;analyse acoustique...</p>
        </div>
      ) : insights ? (
        <>
          {/* Grille des 2 Bento supérieurs (Sujet automatique + Nuage de mots) */}
          <section className={styles.topDualGrid}>
            <AutoAnalysis insights={insights} />
            <KeyPhrases
              keywords={insights.keywords}
              expressions={insights.expressions}
              summary={insights.summary}
            />
          </section>

          {/* Synthèse LLM */}
          <LlmSummary />

          {/* Ventilation du temps de parole */}
          <SpeakingTime people={insights.people} />
        </>
      ) : (
        <EmptyState
          title="Aucune donnée de séance disponible"
          description="Lancez une écoute depuis l'écran Direct : l'analyse IA, les phrases clés et la synthèse apparaîtront ici."
        />
      )}
    </div>
  );
};
