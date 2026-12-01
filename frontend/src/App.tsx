import React, { Suspense } from "react";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { Header } from "./components/layout/Header";
import { Sidebar } from "./components/layout/Sidebar";
import { PageSkeleton } from "./components/ui/PageSkeleton";
import { useUiStore } from "./stores/uiStore";
const DashboardPage = React.lazy(() => import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const VoicesPage = React.lazy(() => import("./pages/VoicesPage").then((m) => ({ default: m.VoicesPage })));
const InsightsPage = React.lazy(() => import("./pages/InsightsPage").then((m) => ({ default: m.InsightsPage })));
const HistoryPage = React.lazy(() => import("./pages/HistoryPage").then((m) => ({ default: m.HistoryPage })));
const StageMode = React.lazy(() => import("./components/stage/StageMode").then((m) => ({ default: m.StageMode })));
import { useWebSocket } from "./hooks/useWebSocket";
import styles from "./App.module.css";

const MainLayout: React.FC = () => {
  const isPresentation = useUiStore((state) => state.isPresentation);
  const setPresentation = useUiStore((state) => state.setPresentation);
  const location = useLocation();
  const showSidebar = location.pathname === "/" && !isPresentation;

  // Écouteur WebSocket global
  useWebSocket();

  // Mode scène : plein écran, sans chrome d'application
  if (isPresentation) {
    return (
      <Suspense fallback={null}>
        <StageMode />
      </Suspense>
    );
  }

  return (
    <div className={styles.appContainer}>
      {/* En-tête fixe en verre dépoli */}
      <Header />

      <div className={styles.bodyLayout}>
        {/* Menu latéral gauche : paramètres de session (écran Direct uniquement) */}
        {showSidebar && (
          <Sidebar
            isPresentation={false}
            onTogglePresentation={() => setPresentation(true)}
          />
        )}

        {/* Espace de travail principal */}
        <main className={styles.mainContent}>
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={location.pathname}
              className={styles.routeView}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
            >
              <Suspense fallback={<PageSkeleton />}>
                <Routes location={location}>
                  <Route path="/" element={<DashboardPage />} />
                  <Route path="/voix" element={<VoicesPage />} />
                  <Route path="/ia" element={<InsightsPage />} />
                  <Route path="/historique" element={<HistoryPage />} />
                </Routes>
              </Suspense>
            </motion.div>
          </AnimatePresence>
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
