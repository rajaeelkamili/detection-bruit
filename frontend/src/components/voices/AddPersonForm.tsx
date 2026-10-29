import React, { useState } from "react";
import { UserPlus, UserCheck, AlertCircle } from "lucide-react";
import { api } from "../../services/api";
import styles from "./AddPersonForm.module.css";

interface AddPersonFormProps {
  onPersonAdded: () => void;
}

export const AddPersonForm: React.FC<AddPersonFormProps> = ({ onPersonAdded }) => {
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;

    setLoading(true);
    setError(null);
    try {
      await api.addSpeaker(trimmed);
      setName("");
      onPersonAdded();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de l'ajout");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className={styles.container}>
      <div className={styles.header}>
        <div className={styles.titleWrap}>
          <UserPlus size={20} className={styles.titleIcon} />
          <h2 className={styles.title}>Ajouter un nouveau membre</h2>
        </div>
        <span className={styles.badge}>Calibration vocale</span>
      </div>

      <form className={styles.form} onSubmit={handleSubmit}>
        <div className={styles.inputRow}>
          <div className={styles.inputWrapper}>
            <UserCheck size={18} className={styles.inputIcon} />
            <input
              type="text"
              className={styles.input}
              placeholder="ex. Thomas, Sarah..."
              value={name}
              onChange={(e) => setName(e.target.value)}
              disabled={loading}
            />
          </div>

          <button
            type="submit"
            className={styles.submitBtn}
            disabled={loading || !name.trim()}
          >
            <UserPlus size={18} />
            <span>{loading ? "Ajout..." : "Ajouter"}</span>
          </button>
        </div>

        <p className={styles.hint}>
          Saisissez un prénom pour configurer le profil et démarrer l&apos;enregistrement de l&apos;empreinte vocale.
        </p>

        {error && (
          <div className={styles.errorAlert}>
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}
      </form>
    </section>
  );
};
