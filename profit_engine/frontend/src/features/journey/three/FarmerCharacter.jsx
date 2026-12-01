import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

/**
 * Stylized 3D Sri Lankan Farmer Character (Pixar / Disney Agritech Aesthetic)
 * Matches the friendly farmer reference with:
 * - Wide-brim woven straw hat with headband
 * - Light cream/ivory button-up shirt with rolled sleeves
 * - Traditional blue/maroon plaid folded sarong
 * - Glossy black rubber gumboots
 * - Trimmed beard and warm smile
 * - Stage-specific authentic tools:
 *   - 'plant': Crouched with polished coconut shell seed bowl (Pol Katuwa)
 *   - 'feed': White knapsack sprayer tank with red cap & brass wand
 *   - 'water': Green hose with brass spray nozzle
 *   - 'protect': Checking rain shelter structure
 *   - 'harvest': Burlap gunny sacks and red leno mesh bags
 */
export default function FarmerCharacter({
  action = 'idle',
  position = [1.1, 0, 0.4],
  rotation = [0, -Math.PI / 4, 0]
}) {
  __useUiLocale();
  const groupRef = useRef();
  const armRef = useRef();
  const waterStreamRef = useRef();

  useFrame((state) => {
    if (!groupRef.current) return;
    const t = state.clock.getElapsedTime();

    // Subtle idle breathing
    groupRef.current.position.y = (position[1] || 0) + Math.sin(t * 2.2) * 0.015;

    // Action-specific limb movement
    if (action === 'feed' && armRef.current) {
      armRef.current.rotation.y = Math.sin(t * 3.0) * 0.32;
      armRef.current.rotation.x = -0.4 + Math.cos(t * 3.0) * 0.08;
    } else if (action === 'water' && armRef.current) {
      armRef.current.rotation.z = Math.sin(t * 2.5) * 0.1 - 0.2;
      if (waterStreamRef.current) {
        waterStreamRef.current.scale.y = 0.9 + Math.sin(t * 8.0) * 0.15;
      }
    } else if (action === 'plant' && armRef.current) {
      armRef.current.rotation.x = -0.75 + Math.sin(t * 2.0) * 0.15;
    } else if (action === 'harvest' && armRef.current) {
      armRef.current.rotation.x = -0.45 + Math.sin(t * 2.2) * 0.22;
    } else if (action === 'prepare' && armRef.current) {
      armRef.current.rotation.x = -0.6 + Math.sin(t * 3.5) * 0.3;
    }
  });

  const isPlantingCrouch = action === 'plant';

  return (
    <group
      ref={groupRef}
      position={[position[0], isPlantingCrouch ? position[1] - 0.15 : position[1], position[2]]}
      rotation={rotation}
    >
      {/* ================= 1. Black Rubber Gumboots ================= */}
      {/* Left Boot */}
      <group position={[-0.09, 0, 0]}>
        {/* Foot base */}
        <mesh position={[0, 0.04, 0.04]} castShadow>
          <boxGeometry args={[0.08, 0.08, 0.16]} />
          <meshStandardMaterial color="#0f172a" roughness={0.3} metalness={0.2} />
        </mesh>
        {/* Boot shaft */}
        <mesh position={[0, 0.14, 0]} castShadow>
          <cylinderGeometry args={[0.048, 0.042, 0.18, 12]} />
          <meshStandardMaterial color="#1e293b" roughness={0.3} metalness={0.2} />
        </mesh>
        {/* Sole accent */}
        <mesh position={[0, 0.01, 0.04]}>
          <boxGeometry args={[0.085, 0.02, 0.17]} />
          <meshStandardMaterial color="#334155" roughness={0.9} />
        </mesh>
      </group>

      {/* Right Boot */}
      <group position={[0.09, 0, 0]}>
        <mesh position={[0, 0.04, 0.04]} castShadow>
          <boxGeometry args={[0.08, 0.08, 0.16]} />
          <meshStandardMaterial color="#0f172a" roughness={0.3} metalness={0.2} />
        </mesh>
        <mesh position={[0, 0.14, 0]} castShadow>
          <cylinderGeometry args={[0.048, 0.042, 0.18, 12]} />
          <meshStandardMaterial color="#1e293b" roughness={0.3} metalness={0.2} />
        </mesh>
        <mesh position={[0, 0.01, 0.04]}>
          <boxGeometry args={[0.085, 0.02, 0.17]} />
          <meshStandardMaterial color="#334155" roughness={0.9} />
        </mesh>
      </group>

      {/* ================= 2. Traditional Plaid Sarong ================= */}
      <group position={[0, 0.28, 0]}>
        {/* Main Sarong Cloth Cylinder */}
        <mesh castShadow>
          <cylinderGeometry args={[0.13, 0.16, 0.32, 14]} />
          <meshStandardMaterial color="#2563eb" roughness={0.8} />
        </mesh>
        {/* Plaid Pattern Stripes */}
        <mesh position={[0, 0.04, 0]}>
          <cylinderGeometry args={[0.135, 0.155, 0.04, 14]} />
          <meshStandardMaterial color="#991b1b" roughness={0.8} />
        </mesh>
        <mesh position={[0, -0.06, 0]}>
          <cylinderGeometry args={[0.145, 0.165, 0.03, 14]} />
          <meshStandardMaterial color="#ffffff" roughness={0.8} />
        </mesh>
        {/* Folded Waist Knot */}
        <mesh position={[0, 0.16, 0.1]}>
          <sphereGeometry args={[0.04, 8, 8]} />
          <meshStandardMaterial color="#1d4ed8" roughness={0.7} />
        </mesh>
      </group>

      {/* ================= 3. Cream Button-Up Shirt with Rolled Sleeves ================= */}
      <group position={[0, 0.54, 0]}>
        {/* Torso Shirt */}
        <mesh castShadow>
          <boxGeometry args={[0.26, 0.28, 0.16]} />
          <meshStandardMaterial color="#fef9c3" roughness={0.75} />
        </mesh>
        {/* Shirt Collar */}
        <mesh position={[0, 0.14, 0.05]} rotation={[0.2, 0, 0]}>
          <boxGeometry args={[0.18, 0.05, 0.08]} />
          <meshStandardMaterial color="#fef08a" roughness={0.8} />
        </mesh>
      </group>

      {/* ================= 4. Friendly Face, Trimmed Beard & Straw Hat ================= */}
      {/* Neck */}
      <mesh position={[0, 0.71, 0]}>
        <cylinderGeometry args={[0.045, 0.055, 0.06, 8]} />
        <meshStandardMaterial color="#d97706" roughness={0.75} />
      </mesh>

      {/* Head */}
      <mesh position={[0, 0.79, 0]} castShadow>
        <sphereGeometry args={[0.09, 14, 14]} />
        <meshStandardMaterial color="#e2a56e" roughness={0.7} />
      </mesh>

      {/* Neat Trimmed Beard & Mustache */}
      <mesh position={[0, 0.76, 0.04]}>
        <sphereGeometry args={[0.065, 10, 10, 0, Math.PI, 0, Math.PI]} />
        <meshStandardMaterial color="#1e293b" roughness={0.9} />
      </mesh>

      {/* Traditional Sri Lankan Wide-Brim Straw Hat (Pan Thoppiya) */}
      <group position={[0, 0.85, 0]}>
        {/* Conical Crown */}
        <mesh position={[0, 0.05, 0]} castShadow>
          <coneGeometry args={[0.14, 0.12, 16]} />
          <meshStandardMaterial color="#eab308" roughness={0.9} />
        </mesh>
        {/* Hatband */}
        <mesh position={[0, 0.015, 0]}>
          <cylinderGeometry args={[0.145, 0.145, 0.025, 16]} />
          <meshStandardMaterial color="#451a03" roughness={0.9} />
        </mesh>
        {/* Wide Brim with Curled Edge */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} castShadow>
          <circleGeometry args={[0.27, 20]} />
          <meshStandardMaterial color="#facc15" roughness={0.9} side={THREE.DoubleSide} />
        </mesh>
      </group>

      {/* ================= 5. Arms & Authentic Stage Tools ================= */}
      {/* Left Arm (Holding coconut shell bowl during plant, or support) */}
      <group position={[-0.16, 0.52, 0.02]}>
        <mesh position={[0, -0.08, 0.04]} rotation={[0.3, 0, 0.2]}>
          <cylinderGeometry args={[0.035, 0.035, 0.2, 8]} />
          <meshStandardMaterial color="#fef9c3" />
        </mesh>
        <mesh position={[0, -0.2, 0.1]}>
          <sphereGeometry args={[0.035, 8, 8]} />
          <meshStandardMaterial color="#e2a56e" />
        </mesh>

        {/* In Stage 5 Plant: Polished Coconut Shell Bowl of Seeds (Pol Katuwa) */}
        {__uiTranslate(action === 'plant' && (
          <group position={[0.02, -0.2, 0.14]}>
            {/* Hollow Coconut Half */}
            <mesh rotation={[Math.PI, 0, 0]}>
              <sphereGeometry args={[0.065, 12, 12, 0, Math.PI * 2, 0, Math.PI / 2]} />
              <meshStandardMaterial color="#451a03" roughness={0.85} side={THREE.DoubleSide} />
            </mesh>
            {/* Golden Seeds filling the bowl */}
            <mesh position={[0, 0.02, 0]}>
              <circleGeometry args={[0.055, 12]} />
              <meshStandardMaterial color="#fde047" roughness={0.6} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Right Arm (Articulated with active tool) */}
      <group ref={armRef} position={[0.16, 0.56, 0]}>
        <mesh position={[0, -0.09, 0.04]} rotation={[0.4, 0, -0.2]}>
          <cylinderGeometry args={[0.035, 0.035, 0.2, 8]} />
          <meshStandardMaterial color="#fef9c3" />
        </mesh>
        <mesh position={[0.04, -0.22, 0.12]}>
          <sphereGeometry args={[0.038, 8, 8]} />
          <meshStandardMaterial color="#e2a56e" />
        </mesh>

        {/* Tool: Fertilizer Knapsack Sprayer Wand */}
        {__uiTranslate(action === 'feed' && (
          <group position={[0.04, -0.22, 0.12]}>
            <mesh position={[0, -0.1, 0.24]} rotation={[Math.PI / 3, 0, 0]}>
              <cylinderGeometry args={[0.01, 0.01, 0.52, 8]} />
              <meshStandardMaterial color="#cbd5e1" metalness={0.8} roughness={0.2} />
            </mesh>
            <mesh position={[0, -0.26, 0.44]}>
              <coneGeometry args={[0.028, 0.06, 8]} />
              <meshStandardMaterial color="#fbbf24" metalness={0.7} />
            </mesh>
            {/* Fine spray mist cone */}
            <mesh position={[0, -0.38, 0.6]} rotation={[Math.PI / 3, 0, 0]}>
              <coneGeometry args={[0.18, 0.32, 12, 1, true]} />
              <meshStandardMaterial color="#fef08a" transparent opacity={0.35} side={THREE.DoubleSide} />
            </mesh>
          </group>
        ))}

        {/* Tool: Water Hose & Shower Nozzle */}
        {__uiTranslate(action === 'water' && (
          <group position={[0.04, -0.22, 0.12]}>
            {/* Green Garden Hose */}
            <mesh position={[-0.04, 0, -0.06]} rotation={[0.4, 0, 0.4]}>
              <cylinderGeometry args={[0.018, 0.018, 0.28, 8]} />
              <meshStandardMaterial color="#15803d" roughness={0.4} />
            </mesh>
            {/* Brass Spray Nozzle */}
            <mesh position={[0, -0.06, 0.16]} rotation={[Math.PI / 4, 0, 0]}>
              <cylinderGeometry args={[0.02, 0.024, 0.28, 8]} />
              <meshStandardMaterial color="#eab308" metalness={0.7} />
            </mesh>
            {/* Arching water droplets spray */}
            <group ref={waterStreamRef} position={[0, -0.16, 0.34]}>
              <mesh position={[0, -0.1, 0.14]} rotation={[Math.PI / 3, 0, 0]}>
                <coneGeometry args={[0.2, 0.36, 12, 1, true]} />
                <meshStandardMaterial color="#38bdf8" transparent opacity={0.48} side={THREE.DoubleSide} />
              </mesh>
            </group>
          </group>
        ))}

        {/* Tool: Planting Hand with Dropping Seeds */}
        {__uiTranslate(action === 'plant' && (
          <group position={[0.04, -0.24, 0.16]}>
            <mesh position={[0, -0.04, 0]}>
              <sphereGeometry args={[0.015, 6, 6]} />
              <meshStandardMaterial color="#fde047" />
            </mesh>
            <mesh position={[0.01, -0.09, 0.01]}>
              <sphereGeometry args={[0.012, 6, 6]} />
              <meshStandardMaterial color="#fde047" />
            </mesh>
          </group>
        ))}

        {/* Tool: Harvest Crop Bundle */}
        {__uiTranslate(action === 'harvest' && (
          <group position={[0.04, -0.22, 0.14]}>
            <mesh position={[0, 0, 0]} rotation={[0, 0, Math.PI / 4]}>
              <cylinderGeometry args={[0.06, 0.08, 0.22, 8]} />
              <meshStandardMaterial color="#ca8a04" roughness={0.8} />
            </mesh>
            <mesh position={[0.05, 0.08, 0]}>
              <sphereGeometry args={[0.07, 8, 8]} />
              <meshStandardMaterial color="#22c55e" />
            </mesh>
          </group>
        ))}
      </group>

      {/* ================= 6. Knapsack Sprayer Tank (Feed Stage) ================= */}
      {__uiTranslate(action === 'feed' && (
        <group position={[0, 0.52, -0.13]}>
          {/* White Tank Body */}
          <mesh castShadow>
            <boxGeometry args={[0.22, 0.34, 0.13]} />
            <meshStandardMaterial color="#ffffff" roughness={0.3} />
          </mesh>
          {/* Red Screw-on Cap */}
          <mesh position={[0, 0.19, 0]}>
            <cylinderGeometry args={[0.05, 0.05, 0.045, 12]} />
            <meshStandardMaterial color="#dc2626" />
          </mesh>
          {/* Black Straps */}
          <mesh position={[0.08, 0, 0.07]}>
            <boxGeometry args={[0.02, 0.32, 0.01]} />
            <meshStandardMaterial color="#0f172a" />
          </mesh>
          <mesh position={[-0.08, 0, 0.07]}>
            <boxGeometry args={[0.02, 0.32, 0.01]} />
            <meshStandardMaterial color="#0f172a" />
          </mesh>
          {/* Flexible Black Hose to Wand */}
          <mesh position={[0.11, -0.15, 0.05]} rotation={[0.4, 0, -0.3]}>
            <cylinderGeometry args={[0.012, 0.012, 0.26, 6]} />
            <meshStandardMaterial color="#0f172a" roughness={0.8} />
          </mesh>
        </group>
      ))}

      {/* ================= 7. Harvest Gunny & Red Mesh Sacks ================= */}
      {__uiTranslate(action === 'harvest' && (
        <group position={[-0.38, 0, 0.2]}>
          {/* 1. Jute Burlap Gunny Sack (Sri Lanka Produce) */}
          <group position={[0, 0.18, 0]}>
            <mesh castShadow>
              <cylinderGeometry args={[0.15, 0.17, 0.36, 12]} />
              <meshStandardMaterial color="#b45309" roughness={0.95} />
            </mesh>
            {/* Tied Sack Top */}
            <mesh position={[0, 0.2, 0]}>
              <cylinderGeometry args={[0.08, 0.08, 0.06, 8]} />
              <meshStandardMaterial color="#78350f" roughness={0.9} />
            </mesh>
          </group>

          {/* 2. Red Mesh Produce Leno Bag */}
          <group position={[0.24, 0.15, -0.08]} rotation={[0, 0.3, 0]}>
            <mesh castShadow>
              <cylinderGeometry args={[0.13, 0.14, 0.3, 12]} />
              <meshStandardMaterial color="#dc2626" roughness={0.6} />
            </mesh>
            <mesh position={[0, 0.16, 0]}>
              <sphereGeometry args={[0.095, 8, 8]} />
              <meshStandardMaterial color="#ef4444" roughness={0.7} />
            </mesh>
          </group>
        </group>
      ))}
    </group>
  );
}
