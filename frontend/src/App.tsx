import React, { useState } from "react";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { Header } from "./components/layout/Header";
import { Sidebar } from "./components/layout/Sidebar";
import { DashboardPage } from "./pages/DashboardPage";
import { VoicesPage } from "./pages/VoicesPage";
import { InsightsPage } from "./pages/InsightsPage";
import { useWebSocket } from "./hooks/useWebSocket";
import { X } from "lucide-react";
import styles from "./App.module.css";

const MainLayout: React.FC = () => {
  const [isPresentation, setIsPresentation] = useState(false);
  const location = useLocation();
  const showSidebar = location.pathname === "/" && !isPresentation;

  // Écouteur WebSocket global
  useWebSocket();

  return (
    <div className={styles.appContainer}>
      {/* En-tête fixe en verre dépoli (masqué en mode présentation) */}
      {!isPresentation && <Header />}

      <div className={`${styles.bodyLayout} ${isPresentation ? styles.noHeader : ""}`}>
        {/* Menu latéral gauche : Paramètres de session (sur l'écran Direct uniquement) */}
        {showSidebar && (
          <Sidebar
            isPresentation={isPresentation}
            onTogglePresentation={() => setIsPresentation(true)}
          />
        )}

        {/* Espace de travail principal */}
        <main className={`${styles.mainContent} ${isPresentation ? styles.presentationMode : ""}`}>
          {isPresentation && (
            <div className={styles.exitPresentationBar}>
              <span>Mode présentation actif</span>
              <button
                className={styles.exitPresentationBtn}
                onClick={() => setIsPresentation(false)}
                type="button"
              >
                <X size={16} />
                <span>Quitter le plein écran</span>
              </button>
            </div>
          )}

          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/voix" element={<VoicesPage />} />
            <Route path="/ia" element={<InsightsPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <MainLayout />
    </BrowserRouter>
  );
};
