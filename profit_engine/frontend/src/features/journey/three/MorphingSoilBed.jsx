import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

/**
 * High-Aesthetic 3D Agricultural Soil Bed Diorama
 * Renders distinct agronomic soil preparations:
 * - 'furrows': Clean, corrugated horizontal plow ridges & drainage troughs
 * - 'raised_beds': Precision DOA-standard raised nursery/bulb beds with perimeter drainage
 * - 'flooded': Wet paddy basin with reflective water layer and earthen paddy bunds (Niyara)
 * - 'rough': Primary tillage rough clods and turned earth
 */
export default function MorphingSoilBed({
  soilType = 'raised_beds', // 'rough' | 'furrows' | 'raised_beds' | 'flooded'
  hasWaterLayer = false,
  waterOpacity = 0.75,
  size = 3.6
}) {
  __useUiLocale();
  const waterRef = useRef();

  // Color mapping based on tilth state
  const soilColor = useMemo(() => {
    switch (soilType) {
      case 'flooded': return '#1a2e22'; // Wet dark silt/puddled mud
      case 'rough': return '#663618';   // Coarse dry cloddy earth
      case 'furrows': return '#4c260f'; // Freshly tilled deep brown loam
      case 'raised_beds':
      default:
        return '#6e3512'; // Well-prepared fertile agricultural soil
    }
  }, [soilType]);

  // Subtle water ripple animation for flooded paddy
  useFrame((state) => {
    if (waterRef.current && hasWaterLayer) {
      const t = state.clock.getElapsedTime();
      waterRef.current.position.y = 0.045 + Math.sin(t * 1.6) * 0.003;
    }
  });

  // Calculate ridge positions for furrows
  const ridgeZPositions = useMemo(() => [-1.2, -0.6, 0, 0.6, 1.2], []);

  return (
    <group position={[0, -0.05, 0]}>
      {/* ================= 1. Architectural Diorama Pedestal Base ================= */}
      {/* Lower Subsoil Stratum (Dark Slate-Earth) */}
      <mesh position={[0, -0.22, 0]} receiveShadow>
        <boxGeometry args={[size + 0.16, 0.16, size + 0.16]} />
        <meshStandardMaterial color="#1c0f06" roughness={0.9} />
      </mesh>

      {/* Upper Topsoil Horizon (Rich Organic Stratum) */}
      <mesh position={[0, -0.08, 0]} receiveShadow castShadow>
        <boxGeometry args={[size + 0.08, 0.14, size + 0.08]} />
        <meshStandardMaterial color="#381b0a" roughness={0.85} />
      </mesh>

      {/* Pedestal Wooden Trim Border */}
      <mesh position={[0, -0.015, 0]}>
        <boxGeometry args={[size + 0.04, 0.03, size + 0.04]} />
        <meshStandardMaterial color="#2d1508" roughness={0.7} />
      </mesh>

      {/* ================= 2. Top Soil Base Surface ================= */}
      <mesh position={[0, 0.002, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[size, size, 24, 24]} />
        <meshStandardMaterial
          color={soilColor}
          roughness={soilType === 'flooded' ? 0.35 : 0.88}
          metalness={soilType === 'flooded' ? 0.2 : 0.04}
        />
      </mesh>

      {/* ================= 3. Plowed Furrows (Horizontal Ridges along X) ================= */}
      {__uiTranslate(soilType === 'furrows' && (
        <group>
          {__uiTranslate(ridgeZPositions.map((z, idx) => (
            <group key={`ridge_${idx}`} position={[0, 0.02, z]}>
              {/* Rounded Upper Ridge Crest (Half cylinder lying along X) */}
              <mesh rotation={[0, 0, Math.PI / 2]} position={[0, 0.05, 0]} receiveShadow castShadow>
                {/* thetaLength = Math.PI creates a top half-cylinder */}
                <cylinderGeometry args={[0.16, 0.22, size * 0.94, 16, 1, false, -Math.PI / 2, Math.PI]} />
                <meshStandardMaterial color="#542c13" roughness={0.9} />
              </mesh>

              {/* Ridge Lower Base Mound */}
              <mesh position={[0, 0.01, 0]} receiveShadow>
                <boxGeometry args={[size * 0.94, 0.04, 0.44]} />
                <meshStandardMaterial color="#421f0a" roughness={0.95} />
              </mesh>

              {/* Sunken Drainage Trough Shadow Line */}
              <mesh position={[0, -0.005, 0.3]} receiveShadow>
                <boxGeometry args={[size * 0.94, 0.01, 0.14]} />
                <meshStandardMaterial color="#220e03" roughness={0.98} />
              </mesh>
            </group>
          )))}
        </group>
      ))}

      {/* ================= 4. Precision Raised Nursery / Bulb Beds ================= */}
      {__uiTranslate(soilType === 'raised_beds' && (
        <group>
          {__uiTranslate([-0.9, 0, 0.9].map((z, idx) => (
            <group key={`bed_${idx}`} position={[0, 0.04, z]}>
              {/* Main Flat-Topped Planting Bed (100 cm equivalent) */}
              <mesh position={[0, 0.02, 0]} receiveShadow castShadow>
                <boxGeometry args={[size * 0.92, 0.08, 0.68]} />
                <meshStandardMaterial color="#783812" roughness={0.8} />
              </mesh>
              {/* Beveled Bed Edges */}
              <mesh position={[0, -0.01, 0.35]} receiveShadow>
                <boxGeometry args={[size * 0.92, 0.03, 0.06]} />
                <meshStandardMaterial color="#4d2208" roughness={0.9} />
              </mesh>
              <mesh position={[0, -0.01, -0.35]} receiveShadow>
                <boxGeometry args={[size * 0.92, 0.03, 0.06]} />
                <meshStandardMaterial color="#4d2208" roughness={0.9} />
              </mesh>
            </group>
          )))}
        </group>
      ))}

      {/* ================= 5. Rough Cloddy Tillage ================= */}
      {__uiTranslate(soilType === 'rough' && (
        <group>
          {__uiTranslate([
            [-0.8, -0.7, 0.1], [0.6, -0.9, 0.12], [-0.4, 0.3, 0.09],
            [0.9, 0.6, 0.11], [-1.1, 0.9, 0.13], [0.1, 0.2, 0.08],
            [-0.5, -1.1, 0.1], [0.4, -0.3, 0.09], [-0.2, 0.8, 0.12],
            [0.8, -0.5, 0.1], [-0.9, -0.2, 0.14], [0.3, 1.1, 0.1]
          ].map(([x, z, r], idx) => (
            <mesh
              key={`clod_${idx}`}
              position={[x, 0.03, z]}
              rotation={[idx * 0.45, idx * 0.8, idx * 0.3]}
              receiveShadow
              castShadow
            >
              <dodecahedronGeometry args={[r]} />
              <meshStandardMaterial color="#50280f" roughness={0.95} />
            </mesh>
          )))}
        </group>
      ))}

      {/* ================= 6. Flooded Paddy Water & Bunds (Niyara) ================= */}
      {__uiTranslate(hasWaterLayer && (
        <group>
          {/* Peripheral Paddy Bunds (නියර) */}
          {/* North & South Bunds */}
          <mesh position={[0, 0.05, (size * 0.94) / 2]} receiveShadow castShadow>
            <boxGeometry args={[size * 0.96, 0.09, 0.14]} />
            <meshStandardMaterial color="#2b4736" roughness={0.8} />
          </mesh>
          <mesh position={[0, 0.05, -(size * 0.94) / 2]} receiveShadow castShadow>
            <boxGeometry args={[size * 0.96, 0.09, 0.14]} />
            <meshStandardMaterial color="#2b4736" roughness={0.8} />
          </mesh>
          {/* East & West Bunds */}
          <mesh position={[(size * 0.94) / 2, 0.05, 0]} receiveShadow castShadow>
            <boxGeometry args={[0.14, 0.09, size * 0.94]} />
            <meshStandardMaterial color="#2b4736" roughness={0.8} />
          </mesh>
          <mesh position={[-(size * 0.94) / 2, 0.05, 0]} receiveShadow castShadow>
            <boxGeometry args={[0.14, 0.09, size * 0.94]} />
            <meshStandardMaterial color="#2b4736" roughness={0.8} />
          </mesh>

          {/* Shimmering Level Water Layer */}
          <mesh ref={waterRef} position={[0, 0.045, 0]} rotation={[-Math.PI / 2, 0, 0]}>
            <planeGeometry args={[size * 0.92, size * 0.92]} />
            <meshStandardMaterial
              color="#38bdf8"
              roughness={0.08}
              metalness={0.25}
              transparent
              opacity={waterOpacity}
            />
          </mesh>
        </group>
      ))}
    </group>
  );
}
