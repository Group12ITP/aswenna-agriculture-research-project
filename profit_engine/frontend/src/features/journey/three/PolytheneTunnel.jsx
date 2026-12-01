import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useMemo } from 'react';
import * as THREE from 'three';

/**
 * Polythene Tunnel / Rain Shelter
 * Depicts the Sri Lankan DOA-standard low polythene rain shelter used for
 * off-season cultivation and high-value vegetable protection against heavy monsoon rain.
 */
export default function PolytheneTunnel({ visible = false, width = 2.8, length = 3.2, height = 1.35 }) {
  __useUiLocale();
  const hoopCount = 6;
  const hoops = useMemo(() => {
    const list = [];
    const step = length / (hoopCount - 1);
    for (let i = 0; i < hoopCount; i++) {
      const z = -length / 2 + i * step;
      list.push(z);
    }
    return list;
  }, [length, hoopCount]);
  if (!visible) return null;

  const radius = width / 2;

  return (
    <group position={[0, 0, 0]}>
      {/* 1. Translucent Polythene Film (Half Cylinder Canopy lying along Z) */}
      <mesh position={[0, 0.08, 0]} rotation={[Math.PI / 2, 0, 0]}>
        {/* Open-ended cylinder sliced in half (thetaLength = Math.PI) */}
        <cylinderGeometry
          args={[radius, radius, length, 32, 1, true, 0, Math.PI]}
        />
        <meshStandardMaterial
          color="#bae6fd"
          roughness={0.2}
          metalness={0.15}
          transparent
          opacity={0.38}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>

      {/* 2. Galvanized Steel / Bamboo Support Arches (Hoops) */}
      {__uiTranslate(hoops.map((zPos, idx) => (
        <group key={`hoop_${idx}`} position={[0, 0.08, zPos]}>
          {/* Half ring arch */}
          <mesh rotation={[0, 0, 0]}>
            <torusGeometry args={[radius, 0.022, 10, 32, Math.PI]} />
            <meshStandardMaterial color="#94a3b8" metalness={0.65} roughness={0.35} />
          </mesh>
          {/* Ground anchor stakes */}
          <mesh position={[-radius, -0.06, 0]}>
            <cylinderGeometry args={[0.02, 0.02, 0.18, 8]} />
            <meshStandardMaterial color="#475569" metalness={0.5} roughness={0.5} />
          </mesh>
          <mesh position={[radius, -0.06, 0]}>
            <cylinderGeometry args={[0.02, 0.02, 0.18, 8]} />
            <meshStandardMaterial color="#475569" metalness={0.5} roughness={0.5} />
          </mesh>
        </group>
      )))}

      {/* 3. Top Longitudinal Ridge Pole (running along Z axis) */}
      <mesh position={[0, radius + 0.08, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.02, 0.02, length + 0.08, 12]} />
        <meshStandardMaterial color="#cbd5e1" metalness={0.6} roughness={0.4} />
      </mesh>

      {/* 4. Side Tension Guy Wires */}
      <mesh position={[-radius - 0.05, 0.04, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.008, 0.008, length + 0.1, 8]} />
        <meshStandardMaterial color="#64748b" metalness={0.8} />
      </mesh>
      <mesh position={[radius + 0.05, 0.04, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.008, 0.008, length + 0.1, 8]} />
        <meshStandardMaterial color="#64748b" metalness={0.8} />
      </mesh>
    </group>
  );
}
