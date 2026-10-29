import React from "react";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "../../context/ThemeContext";
import styles from "./ThemeToggle.module.css";

export const ThemeToggle: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      onClick={toggleTheme}
      className={styles.themeToggle}
      title={isDark ? "Passer en mode clair" : "Passer en mode sombre"}
      aria-label="Basculer le mode sombre"
      type="button"
    >
      {isDark ? <Sun size={18} /> : <Moon size={18} />}
      <span className={styles.label}>{isDark ? "Mode clair" : "Mode sombre"}</span>
    </button>
  );
};
