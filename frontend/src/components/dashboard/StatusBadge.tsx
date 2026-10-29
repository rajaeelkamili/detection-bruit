import React from "react";
import { GraduationCap, MessagesSquare, Volume2, AlertTriangle } from "lucide-react";
import type { UtteranceLabel } from "../../types";
import styles from "./StatusBadge.module.css";

interface StatusBadgeProps {
  label: UtteranceLabel | string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label }) => {
  const getBadgeConfig = () => {
    switch (label) {
      case "information":
        return {
          className: styles.info,
          icon: <GraduationCap size={12} />,
          text: "Information",
        };
      case "bavardage":
        return {
          className: styles.bavardage,
          icon: <MessagesSquare size={12} />,
          text: "Bavardage",
        };
      case "cri":
        return {
          className: styles.cri,
          icon: <AlertTriangle size={12} />,
          text: "Cri",
        };
      case "bruit":
      default:
        return {
          className: styles.bruit,
          icon: <Volume2 size={12} />,
          text: "Bruit",
        };
    }
  };

  const config = getBadgeConfig();

  return (
    <span className={`${styles.badge} ${config.className}`}>
      {config.icon}
      <span>{config.text}</span>
    </span>
  );
};
