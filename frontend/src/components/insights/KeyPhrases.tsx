import React from "react";
import { Search } from "lucide-react";
import styles from "./KeyPhrases.module.css";

interface KeyPhrasesProps {
  keywords?: Array<{ mot: string; score: number }>;
  expressions?: string[];
  summary?: Array<{ personne: string; texte: string }>;
}

export const KeyPhrases: React.FC<KeyPhrasesProps> = ({
  keywords = [],
  expressions = [],
  summary = [],
}) => {
  const allChips = [
    ...keywords.map((k, i) => ({ text: k.mot, score: k.score, isExpr: false, idx: i })),
    ...expressions.map((e, i) => ({ text: e, score: 2, isExpr: true, idx: i })),
  ];

  // Variations de styles pour le nuage de mots comme dans Stitch
  const getChipStyle = (index: number) => {
    const cycle = index % 5;
    if (cycle === 0) return styles.chipPrimary;
    if (cycle === 1) return styles.chipEmerald;
    if (cycle === 2) return styles.chipBlue;
    if (cycle === 3) return styles.chipTeal;
    return styles.chipSubtle;
  };

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <h2 className={styles.title}>Mots et expressions qui reviennent le plus</h2>
        <span className={styles.badge}>Aperçu dynamique</span>
      </div>

      <div className={styles.body}>
        {allChips.length === 0 ? (
          <div className={styles.emptyState}>
            <div className={styles.emptyIconWrap}>
              <Search size={18} />
            </div>
            <p className={styles.emptyText}>Pas encore assez de phrases analysées pour extraire un nuage lexical.</p>
          </div>
        ) : (
          <div className={styles.chipsContainer}>
            {allChips.map((chip, idx) => (
              <span
                key={`${chip.text}-${idx}`}
                className={`${styles.chip} ${getChipStyle(idx)}`}
              >
                {chip.text}
              </span>
            ))}
          </div>
        )}

        {/* Phrases clés extraites si présentes */}
        {summary && summary.length > 0 && (
          <div className={styles.extractiveSection}>
            <span className={styles.extractiveLabel}>Extraits saillants :</span>
            <div className={styles.extractiveList}>
              {summary.slice(0, 3).map((item, i) => (
                <div key={i} className={styles.extractiveItem}>
                  <strong className={styles.speakerName}>{item.personne} :</strong>
                  <span className={styles.speakerText}>« {item.texte} »</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className={styles.footer}>
        <span className={styles.footerNote}>Nuage lexical calculé sur les dernières occurrences</span>
        <span className={styles.footerLink}>Lexique synchronisé</span>
      </div>
    </div>
  );
};
