import React, { useEffect, useState } from "react";
import { Users, AlertTriangle, Square } from "lucide-react";
import { api } from "../services/api";
import { useSessionStore } from "../stores/sessionStore";
import type { SpeakerProfile } from "../types";
import { VoiceCard } from "../components/voices/VoiceCard";
import { AddPersonForm } from "../components/voices/AddPersonForm";
import { EnrollRecorder } from "../components/voices/EnrollRecorder";
import { QuickTest } from "../components/voices/QuickTest";
import styles from "./VoicesPage.module.css";

export const VoicesPage: React.FC = () => {
  const status = useSessionStore((state) => state.status);
  const isListening = status === "running";

  const [profiles, setProfiles] = useState<SpeakerProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [enrollingSpeaker, setEnrollingSpeaker] = useState<string | null>(null);

  const fetchProfiles = async () => {
    try {
      setLoading(true);
      const list = await api.listSpeakers();
      setProfiles(list);
    } catch (err) {
      console.error("Erreur récupération profils vocaux :", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProfiles();
  }, []);

  const handleDelete = async (name: string) => {
    try {
      await api.deleteSpeaker(name);
      await fetchProfiles();
    } catch (err) {
      console.error("Erreur suppression locuteur :", err);
    }
  };

  const handleStop = async () => {
    try {
      await api.stopSession();
    } catch (err) {
      console.error("Erreur à l'arrêt de session :", err);
    }
  };

  return (
    <div className={styles.page}>
      {/* 1. En-tête de section Bento */}
      <section className={styles.headerSection}>
        <div className={styles.headerTitleGroup}>
          <div className={styles.headerIconWrap}>
            <Users size={24} />
          </div>
          <div className={styles.headerText}>
            <h1 className={styles.heading}>Voix de l&apos;équipe</h1>
            <p className={styles.subheading}>
              Ajoutez, entraînez ou supprimez les profils vocaux de vos collaborateurs.
            </p>
          </div>
        </div>

        <div className={styles.modelStatusBadge}>
          <span className={styles.modelStatusDot} />
          <span>{profiles.length} profil{profiles.length > 1 ? "s" : ""} configuré{profiles.length > 1 ? "s" : ""} · Modèle Resemblyzer prêt</span>
        </div>
      </section>

      {/* 2. Bannière d'alerte si écoute en direct active */}
      {isListening && (
        <aside className={styles.alertBanner}>
          <div className={styles.alertContent}>
            <div className={styles.alertIconWrap}>
              <AlertTriangle size={20} />
            </div>
            <div className={styles.alertTextGroup}>
              <strong className={styles.alertTitle}>L&apos;écoute en direct est active</strong>
              <span className={styles.alertDesc}>
                Arrêtez la séance acoustique en cours avant d&apos;enregistrer une nouvelle empreinte vocale.
              </span>
            </div>
          </div>

          <button
            type="button"
            className={styles.alertStopBtn}
            onClick={handleStop}
          >
            <Square size={16} fill="currentColor" />
            <span>Arrêter l&apos;écoute</span>
          </button>
        </aside>
      )}

      {/* 3. Ajouter un nouveau membre */}
      <AddPersonForm onPersonAdded={fetchProfiles} />

      {/* 4. Grille des profils membres */}
      <section className={styles.cardsSection}>
        {loading ? (
          <div className={styles.loadingState}>
            <span>Chargement des profils vocaux...</span>
          </div>
        ) : (
          <div className={styles.profilesGrid}>
            {profiles.map((profile, index) => (
              <VoiceCard
                key={profile.name}
                profile={profile}
                colorIndex={index}
                onRecord={(name: string) => setEnrollingSpeaker(name)}
                onDelete={handleDelete}
                disabled={isListening}
              />
            ))}
          </div>
        )}
      </section>

      {/* 5. Carte Bento : Qui parle ? Test rapide de 4 secondes */}
      <QuickTest />

      {/* 6. Modale d'enregistrement vocal (si en cours) */}
      {enrollingSpeaker && (
        <EnrollRecorder
          speakerName={enrollingSpeaker}
          onClose={() => setEnrollingSpeaker(null)}
          onEnrolled={() => {
            fetchProfiles();
          }}
        />
      )}
    </div>
  );
};
