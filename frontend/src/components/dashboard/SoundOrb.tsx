import React, { useState, useEffect, Suspense, useMemo } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { useTheme } from "../../context/ThemeContext";
import { getAcousticZone } from "../../constants/acoustics";
import { OrbMesh } from "./OrbMesh";
import { FallbackOrbSvg } from "./FallbackOrbSvg";
import styles from "./SoundOrb.module.css";

interface SoundOrbProps {
  db: number;
  isRunning: boolean;
  variant?: "default" | "stage";
  themeOverride?: "light" | "dark";
}

// Cadrage adaptatif : calcul de la distance caméra à partir du rayon maximal déformé avec 25% de marge
const ResponsiveCamera: React.FC = () => {
  const { camera, size } = useThree();

  useEffect(() => {
    const fov = 45;
    // Rayon de la sphère = 1.0, amplitude max de déformation = 0.24 -> Rmax = 1.24
    // Marge de sécurité requise = +25% -> Rbound = 1.24 * 1.25 = 1.55
    const boundRadius = 1.55;

    const vFovRad = (fov * Math.PI) / 180;
    const aspect = size.width / Math.max(size.height, 1);

    // Calcul de la distance garantissant l'absence totale de rognage
    const distanceVertical = boundRadius / Math.tan(vFovRad / 2);
    const distanceHorizontal = boundRadius / (Math.tan(vFovRad / 2) * aspect);
    const distance = Math.max(distanceVertical, distanceHorizontal, 3.8);

    camera.position.set(0, 0, distance);
    if ("fov" in camera) {
      (camera as THREE.PerspectiveCamera).fov = fov;
      (camera as THREE.PerspectiveCamera).aspect = aspect;
      (camera as THREE.PerspectiveCamera).updateProjectionMatrix();
    }
  }, [camera, size]);

  return null;
};

export const SoundOrb: React.FC<SoundOrbProps> = ({
  db,
  isRunning,
  variant = "default",
  themeOverride,
}) => {
  const { theme: appTheme } = useTheme();
  const theme = themeOverride ?? appTheme;
  const [webGLSupported, setWebGLSupported] = useState(true);
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    // Détection de WebGL avec gestion des exceptions
    try {
      const canvas = document.createElement("canvas");
      const gl =
        canvas.getContext("webgl", { failIfMajorPerformanceCaveat: false }) ||
        canvas.getContext("experimental-webgl");
      if (!gl) {
        setWebGLSupported(false);
      }
    } catch {
      setWebGLSupported(false);
    }

    // Détection prefers-reduced-motion
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(mediaQuery.matches);
    const handler = (e: MediaQueryListEvent) => setReducedMotion(e.matches);
    mediaQuery.addEventListener("change", handler);
    return () => mediaQuery.removeEventListener("change", handler);
  }, []);

  // Couleur du halo diffus selon l'état acoustique et le thème
  const haloColor = useMemo(() => {
    const isDark = theme === "dark";
    if (!isRunning || db === 0) {
      return isDark ? "rgba(129, 140, 248, 0.3)" : "rgba(129, 140, 248, 0.22)";
    }
    if (db < 50) {
      return isDark ? "rgba(16, 185, 129, 0.32)" : "rgba(16, 185, 129, 0.22)";
    }
    if (db <= 65) {
      return isDark ? "rgba(59, 130, 246, 0.32)" : "rgba(59, 130, 246, 0.22)";
    }
    if (db <= 78) {
      return isDark ? "rgba(245, 158, 11, 0.32)" : "rgba(245, 158, 11, 0.22)";
    }
    return isDark ? "rgba(239, 68, 68, 0.38)" : "rgba(239, 68, 68, 0.26)";
  }, [isRunning, db, theme]);

  const zone = getAcousticZone(isRunning ? db : 0, isRunning);
  const ringPct = isRunning ? Math.max(0, Math.min(db, 100)) : 0;

  return (
    <div className={`${styles.orbContainer} ${variant === "stage" ? styles.stage : ""}`}>
      {/* Halo lumineux diffus d'arrière-plan */}
      <div
        className={styles.diffuseHalo}
        style={{
          background: `radial-gradient(circle, ${haloColor} 0%, transparent 70%)`,
        }}
      />

      {/* Anneau de progression du niveau sonore */}
      <svg className={styles.zoneRing} viewBox="0 0 120 120" aria-hidden="true">
        <circle className={styles.ringTrack} cx="60" cy="60" r="56" pathLength={100} />
        <circle
          className={styles.ringProgress}
          cx="60"
          cy="60"
          r="56"
          pathLength={100}
          style={{ stroke: zone.color, strokeDasharray: `${ringPct} 100` }}
        />
      </svg>

      {/* Rendu WebGL 3D ou Solution de repli SVG */}
      {!webGLSupported ? (
        <FallbackOrbSvg db={db} isRunning={isRunning} theme={theme} />
      ) : (
        <Suspense fallback={<FallbackOrbSvg db={db} isRunning={isRunning} theme={theme} />}>
          <Canvas
            className={styles.canvas}
            gl={{
              antialias: true,
              alpha: true,
              powerPreference: "high-performance",
            }}
            dpr={[1, 2]}
            onCreated={({ gl }) => {
              gl.domElement.addEventListener(
                "webglcontextlost",
                () => setWebGLSupported(false),
                { once: true }
              );
            }}
          >
            <ResponsiveCamera />
            <OrbMesh
              db={db}
              isRunning={isRunning}
              theme={theme}
              reducedMotion={reducedMotion}
            />
          </Canvas>
        </Suspense>
      )}

      {/* Chiffre dB et unité au centre de l'orbe en HTML (contraste >= 4.5:1) */}
      <div className={styles.dbOverlay}>
        <span className={styles.dbValue}>
          {isRunning ? Math.round(db) : 0}
        </span>
        <span className={styles.dbUnit}>dB SPL</span>
      </div>
    </div>
  );
};

export default SoundOrb;
