import React from "react";
import { Activity } from "lucide-react";
import { useSessionStore } from "../../stores/sessionStore";
import { ThemeToggle } from "./ThemeToggle";
import { TabNav } from "./TabNav";
import styles from "./Header.module.css";

export const Header: React.FC = () => {
  const { status, mode, isMock, backendReachable, liveDb } = useSessionStore();

  const isRunning = status === "running";
  const isDemo = mode === "demo";

  // Statut unifié
  const getStatusDisplay = () => {
    if (!backendReachable) return { label: "Hors ligne", className: styles.offline, dotClass: styles.dotOffline };
    if (isRunning) {
      const label = isDemo ? "Démo active" : `En direct · ${liveDb.toFixed(0)} dB`;
      return { label, className: styles.live, dotClass: styles.dotLive };
    }
    return { label: "À l'arrêt", className: styles.stopped, dotClass: styles.dotStopped };
  };

  const currentStatus = getStatusDisplay();

  return (
    <header className={styles.header}>
      <div className={styles.innerContainer}>
        {/* Ligne 1 : Brand, statut unifié, bascule thème, profil */}
        <div className={styles.topRow}>
          <div className={styles.brand}>
            <div className={styles.logoIcon}>
              <Activity size={20} strokeWidth={2.2} />
            </div>
            <span className={styles.brandName}>SoundScope</span>
          </div>

          <div className={styles.actions}>
            {isMock && <span className={styles.mockBadge}>MOCK</span>}

            <div className={`${styles.statusBadge} ${currentStatus.className}`}>
              <span className={`${styles.statusDot} ${currentStatus.dotClass}`} />
              <span className={styles.statusText}>{currentStatus.label}</span>
            </div>

            <ThemeToggle />

            {/* Avatar administrateur / animateur */}
            <div className={styles.userAvatar} title="Compte Animateur">
              <span>S</span>
            </div>
          </div>
        </div>

        {/* Ligne 2 : Navigation d'onglets */}
        <div className={styles.navRow}>
          <TabNav />
        </div>
      </div>
    </header>
  );
};
