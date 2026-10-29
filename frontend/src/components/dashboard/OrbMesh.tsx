import React, { useRef, useMemo, useEffect } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface OrbMeshProps {
  db: number;
  isRunning: boolean;
  theme: "light" | "dark";
  reducedMotion?: boolean;
}

// Couleurs sémantiques cibles
const STATE_COLORS = {
  inactive: {
    coreLight: "#eef2ff",
    coreDark: "#1e1b4b",
    rim: "#818cf8",
  },
  calm: {
    coreLight: "#ecfdf5",
    coreDark: "#064e3b",
    rim: "#10b981",
  },
  dialogue: {
    coreLight: "#eff6ff",
    coreDark: "#1e3a8a",
    rim: "#3b82f6",
  },
  noisy: {
    coreLight: "#fffbeb",
    coreDark: "#78350f",
    rim: "#f59e0b",
  },
  scream: {
    coreLight: "#fef2f2",
    coreDark: "#7f1d1d",
    rim: "#ef4444",
  },
};

const vertexShader = /* glsl */ `
  uniform float uTime;
  uniform float uDistort;
  uniform float uSpeed;

  varying vec3 vNormal;
  varying vec3 vViewDir;
  varying float vNoise;

  // Déformation trigonométrique douce 3D (organique et sans coupure)
  float getDeformNoise(vec3 p, float t, float spd) {
    vec3 q = p * 1.4 + vec3(t * spd * 0.35, t * spd * 0.28, t * spd * 0.22);
    float n1 = sin(q.x + sin(q.y * 1.25) + sin(q.z * 1.45));
    float n2 = cos(q.y * 1.35 + cos(q.z * 1.15) + cos(q.x * 1.25));
    float n3 = sin(q.z * 1.2 + sin(q.x * 1.3) + sin(q.y * 1.1));
    return (n1 + n2 + n3) * 0.333;
  }

  void main() {
    vNormal = normalize(normalMatrix * normal);
    float noise = getDeformNoise(position, uTime, uSpeed);
    vNoise = noise;

    // Déplacement délicat le long de la normale
    vec3 displaced = position + normal * (noise * uDistort);

    vec4 mvPosition = modelViewMatrix * vec4(displaced, 1.0);
    vViewDir = normalize(-mvPosition.xyz);
    gl_Position = projectionMatrix * mvPosition;
  }
`;

const fragmentShader = /* glsl */ `
  uniform vec3 uColorCore;
  uniform vec3 uColorRim;
  uniform float uFresnelPower;
  uniform float uOpacity;

  varying vec3 vNormal;
  varying vec3 vViewDir;
  varying float vNoise;

  void main() {
    vec3 normal = normalize(vNormal);
    vec3 viewDir = normalize(vViewDir);

    // Effet Fresnel doux : bord lumineux, centre translucide
    float NdotV = max(0.0, dot(normal, viewDir));
    float fresnel = pow(1.0 - NdotV, uFresnelPower);

    // Interpolation douce du centre vers le bord sans point spéculaire dur
    vec3 color = mix(uColorCore, uColorRim, clamp(fresnel * 1.25, 0.0, 1.0));
    color += uColorRim * (vNoise * 0.06);

    // Opacité progressive
    float alpha = mix(uOpacity * 0.72, uOpacity, fresnel);

    gl_FragColor = vec4(color, alpha);
  }
`;

export const OrbMesh: React.FC<OrbMeshProps> = ({
  db,
  isRunning,
  theme,
  reducedMotion = false,
}) => {
  const meshRef = useRef<THREE.Mesh>(null);
  const materialRef = useRef<THREE.ShaderMaterial>(null);

  const isDark = theme === "dark";

  // Sélection de l'état cible
  const targetColors = useMemo(() => {
    if (!isRunning || db === 0) return STATE_COLORS.inactive;
    if (db < 50) return STATE_COLORS.calm;
    if (db <= 65) return STATE_COLORS.dialogue;
    if (db <= 78) return STATE_COLORS.noisy;
    return STATE_COLORS.scream;
  }, [isRunning, db]);

  // Normalisation du volume entre 0 et 1 (30 dB -> 95 dB)
  const normalizedDb = Math.max(0, Math.min((db - 35) / 55, 1));

  // Couleurs cibles réutilisables (évite les allocations dans useFrame)
  const targetCoreColor = useMemo(
    () => new THREE.Color(isDark ? targetColors.coreDark : targetColors.coreLight),
    [isDark, targetColors]
  );
  const targetRimColor = useMemo(
    () => new THREE.Color(targetColors.rim),
    [targetColors]
  );

  // Uniforms du shader
  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uDistort: { value: 0.06 },
      uSpeed: { value: 0.8 },
      uColorCore: {
        value: targetCoreColor.clone(),
      },
      uColorRim: {
        value: targetRimColor.clone(),
      },
      uFresnelPower: { value: 2.2 },
      uOpacity: { value: isDark ? 0.92 : 0.84 },
    }),
    []
  );

  // Animation par frame
  useFrame((state) => {
    if (!materialRef.current || !meshRef.current) return;
    const time = state.clock.getElapsedTime();

    if (!reducedMotion) {
      meshRef.current.rotation.x = time * 0.12;
      meshRef.current.rotation.y = time * 0.18;

      // Amplitude de déformation et vitesse proportionnelles au dB
      const targetDistort = isRunning ? 0.06 + normalizedDb * 0.18 : 0.04;
      const targetSpeed = isRunning ? 0.9 + normalizedDb * 1.8 : 0.55;

      materialRef.current.uniforms.uTime.value = time;
      materialRef.current.uniforms.uDistort.value = THREE.MathUtils.lerp(
        materialRef.current.uniforms.uDistort.value,
        targetDistort,
        0.08
      );
      materialRef.current.uniforms.uSpeed.value = THREE.MathUtils.lerp(
        materialRef.current.uniforms.uSpeed.value,
        targetSpeed,
        0.08
      );
    } else {
      materialRef.current.uniforms.uDistort.value = 0.0;
      materialRef.current.uniforms.uSpeed.value = 0.0;
    }

    // Transition fluide de couleur vers l'état cible (lerp)
    materialRef.current.uniforms.uColorCore.value.lerp(targetCoreColor, 0.06);
    materialRef.current.uniforms.uColorRim.value.lerp(targetRimColor, 0.06);
    materialRef.current.uniforms.uOpacity.value = isDark ? 0.92 : 0.84;
  });

  // Nettoyage propre au démontage
  useEffect(() => {
    const mesh = meshRef.current;
    const mat = materialRef.current;
    return () => {
      mesh?.geometry.dispose();
      mat?.dispose();
    };
  }, []);

  return (
    <mesh ref={meshRef}>
      <sphereGeometry args={[1.0, 64, 64]} />
      <shaderMaterial
        ref={materialRef}
        vertexShader={vertexShader}
        fragmentShader={fragmentShader}
        uniforms={uniforms}
        transparent={true}
        depthWrite={false}
        blending={THREE.NormalBlending}
      />
    </mesh>
  );
};

export default OrbMesh;
