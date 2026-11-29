import React, { Suspense, useState } from "react";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { Header } from "./components/layout/Header";
import { Sidebar } from "./components/layout/Sidebar";
const DashboardPage = React.lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const VoicesPage = React.lazy(() => import("./pages/VoicesPage").then((m) => ({ default: m.VoicesPage })));
const InsightsPage = React.lazy(() => import("./pages/InsightsPage").then((m) => ({ default: m.InsightsPage })));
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

          <Suspense fallback={<div style={{ padding: "2rem", textAlign: "center" }}>Chargement…</div>}>
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/voix" element={<VoicesPage />} />
              <Route path="/ia" element={<InsightsPage />} />
            </Routes>
          </Suspense>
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
