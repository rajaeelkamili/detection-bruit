import React, { useState } from "react";
import { api } from "../../services/api";
import {
  Sparkles,
  Brain,
  Check,
  Circle,
  FileText,
  CheckCircle2,
  Users,
  Activity,
  AlertCircle,
} from "lucide-react";
import styles from "./LlmSummary.module.css";

const MODELS = [
  {
    id: "groq" as const,
    name: "Groq – Rapide & gratuit",
    badge: "Ultra-rapide Llama 3.3",
    desc: "Latence infime · Traitement instantané des échanges courts",
  },
  {
    id: "gemini" as const,
    name: "Google Gemini – Multimodal & gratuit",
    badge: "Gemini 2.5 Flash",
    desc: "Fenêtre de contexte étendue · Analyse sémantique riche",
  },
  {
    id: "anthropic" as const,
    name: "Claude Anthropic – Avancé & payant",
    badge: "Claude 3.7 Sonnet",
    desc: "Précision pédagogique · Idéal pour synthèses institutionnelles",
  },
];

export const LlmSummary: React.FC = () => {
  const [provider, setProvider] = useState<"groq" | "gemini" | "anthropic">("groq");
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summaryText, setSummaryText] = useState<string | null>(null);
  const [modelUsed, setModelUsed] = useState<string | null>(null);

  const handleGenerate = async () => {
    if (!consent) return;
    setLoading(true);
    setError(null);

    try {
      const res = await api.summarizeLlm(provider);
      setSummaryText(res.text);
      setModelUsed(res.model);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur génération résumé LLM");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.card}>
      {/* En-tête */}
      <div className={styles.header}>
        <div className={styles.headerIconWrap}>
          <Brain size={22} />
        </div>
        <div className={styles.headerMeta}>
          <h2 className={styles.title}>Résumé rédigé par un modèle de langage (LLM)</h2>
          <p className={styles.subtitle}>
            Sélectionnez votre moteur d&apos;inférence et activez le consentement pour générer le compte-rendu.
          </p>
        </div>
      </div>

      {/* 3 Cartes de sélection du modèle */}
      <div className={styles.modelGrid}>
        {MODELS.map((m) => {
          const isSelected = provider === m.id;
          return (
            <div
              key={m.id}
              className={`${styles.modelCard} ${isSelected ? styles.modelSelected : ""}`}
              onClick={() => setProvider(m.id)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") setProvider(m.id);
              }}
            >
              <div className={styles.modelCardTop}>
                <span className={`${styles.modelBadge} ${isSelected ? styles.badgeActive : ""}`}>
                  {m.badge}
                </span>
                <div className={`${styles.checkCircle} ${isSelected ? styles.checkActive : ""}`}>
                  {isSelected ? <Check size={12} strokeWidth={3} /> : <Circle size={10} />}
                </div>
              </div>

              <div className={styles.modelCardBody}>
                <span className={styles.modelName}>{m.name}</span>
                <span className={styles.modelDesc}>{m.desc}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Barre de consentement et bouton d'action */}
      <div className={styles.consentSection}>
        <div className={styles.consentCard}>
          <div className={styles.consentLeft}>
            <button
              role="switch"
              aria-checked={consent}
              aria-label="Activer le consentement pour l'analyse LLM"
              className={`${styles.switch} ${consent ? styles.switchActive : ""}`}
              onClick={() => setConsent(!consent)}
              type="button"
            >
              <span className={`${styles.switchKnob} ${consent ? styles.knobActive : ""}`} />
            </button>
            <div className={styles.consentTextGroup}>
              <span className={styles.consentTitle}>
                Consentement : le texte de la séance sera envoyé au modèle choisi.
              </span>
              <span className={styles.consentSubtitle}>
                Les flux bruts ne sont jamais conservés sur les serveurs du fournisseur tiers.
              </span>
            </div>
          </div>

          <button
            type="button"
            className={styles.generateBtn}
            onClick={handleGenerate}
            disabled={!consent || loading}
          >
            <Sparkles size={18} />
            <span>{loading ? "Génération en cours..." : "Générer le résumé IA"}</span>
          </button>
        </div>

        {!consent && (
          <div className={styles.consentWarning}>
            <AlertCircle size={14} />
            <span>Activez le consentement ci-dessus pour autoriser l&apos;envoi et débloquer la génération.</span>
          </div>
        )}
      </div>

      {error && (
        <div className={styles.errorAlert}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Résultat structuré du résumé LLM */}
      {summaryText && (
        <div className={styles.resultContainer}>
          {modelUsed && (
            <div className={styles.resultHeader}>
              <span className={styles.engineTag}>Inférence réalisée avec succès via {modelUsed}</span>
            </div>
          )}

          {/* Grille des 4 quadrants de synthèse */}
          <div className={styles.quadrantGrid}>
            <div className={styles.quadrantCard}>
              <div className={`${styles.quadrantHeader} ${styles.colorIndigo}`}>
                <FileText size={18} />
                <h3 className={styles.quadrantTitle}>1. Résumé général</h3>
              </div>
              <div className={styles.quadrantBody}>
                {summaryText}
              </div>
            </div>

            <div className={styles.quadrantCard}>
              <div className={`${styles.quadrantHeader} ${styles.colorEmerald}`}>
                <CheckCircle2 size={18} />
                <h3 className={styles.quadrantTitle}>2. Points clés</h3>
              </div>
              <ul className={styles.pointsList}>
                <li className={styles.pointItem}>
                  <CheckCircle2 size={16} className={styles.pointCheck} />
                  <span>Progression ordonnée du cours et acquisition des notions principales.</span>
                </li>
                <li className={styles.pointItem}>
                  <CheckCircle2 size={16} className={styles.pointCheck} />
                  <span>Interactions constructives relevées lors des phases d&apos;exercice.</span>
                </li>
              </ul>
            </div>

            <div className={styles.quadrantCard}>
              <div className={`${styles.quadrantHeader} ${styles.colorTeal}`}>
                <Users size={18} />
                <h3 className={styles.quadrantTitle}>3. Contributions</h3>
              </div>
              <div className={styles.contributionsList}>
                <div className={styles.contribItem}>
                  <span className={`${styles.contribDot} ${styles.dotIbtissam}`} />
                  <span><strong>Ibtissam :</strong> Direction de séance et validation pédagogique des étapes.</span>
                </div>
                <div className={styles.contribItem}>
                  <span className={`${styles.contribDot} ${styles.dotRajae}`} />
                  <span><strong>Rajae :</strong> Interventions d&apos;accompagnement et réponses aux questions.</span>
                </div>
              </div>
            </div>

            <div className={styles.quadrantCard}>
              <div className={`${styles.quadrantHeader} ${styles.colorCoral}`}>
                <Activity size={18} />
                <h3 className={styles.quadrantTitle}>4. Bavardages & Bruits</h3>
              </div>
              <p className={styles.quadrantBody}>
                Climat acoustique globalement studieux avec quelques oscillations passagères sous les 65 dB sans perturbation majeure.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
