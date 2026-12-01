import React from "react";
import { NavLink } from "react-router-dom";
import styles from "./TabNav.module.css";

export const TabNav: React.FC = () => {
  return (
    <nav className={styles.nav} aria-label="Navigation principale">
      <NavLink
        to="/"
        className={({ isActive }) =>
          `${styles.tab} ${isActive ? styles.activeTab : ""}`
        }
        end
      >
        Direct
      </NavLink>

      <NavLink
        to="/voix"
        className={({ isActive }) =>
          `${styles.tab} ${isActive ? styles.activeTab : ""}`
        }
      >
        Voix de l'équipe
      </NavLink>

      <NavLink
        to="/ia"
        className={({ isActive }) =>
          `${styles.tab} ${isActive ? styles.activeTab : ""}`
        }
      >
        Analyse IA
      </NavLink>

      <NavLink
        to="/historique"
        className={({ isActive }) =>
          `${styles.tab} ${isActive ? styles.activeTab : ""}`
        }
      >
        Historique
      </NavLink>
    </nav>
  );
};
