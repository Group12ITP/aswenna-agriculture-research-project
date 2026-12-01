import React, { useRef, useMemo, useEffect } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

const PARTICLE_COUNT = 320;

export default function FertilizerFx({ active = false, fertilizerType = 'urea', onComplete }) {
  const pointsRef = useRef();
  const startTime = useRef(0);
  const isPlaying = useRef(false);

  // Generate particle positions, velocities, and color assignments
  const { positions, velocities, colors, basePositions } = useMemo(() => {
    const pos = new Float32Array(PARTICLE_COUNT * 3);
    const basePos = new Float32Array(PARTICLE_COUNT * 3);
    const vel = new Float32Array(PARTICLE_COUNT * 3);
    const col = new Float32Array(PARTICLE_COUNT * 3);

    const ureaColor = new THREE.Color('#f8fafc'); // White prills
    const tspColor = new THREE.Color('#64748b');  // Grey TSP
    const mopColor = new THREE.Color('#ea580c');  // Red-orange MOP

    for (let i = 0; i < PARTICLE_COUNT; i++) {
      const idx = i * 3;
      // Scatter over the soil bed
      const x = (Math.random() - 0.5) * 3.2;
      const y = 1.6 + Math.random() * 1.2; // Start above field
      const z = (Math.random() - 0.5) * 3.2;

      pos[idx] = x;
      pos[idx + 1] = y;
      pos[idx + 2] = z;

      basePos[idx] = x;
      basePos[idx + 1] = y;
      basePos[idx + 2] = z;

      vel[idx] = (Math.random() - 0.5) * 0.15;
      vel[idx + 1] = -1.5 - Math.random() * 1.5; // Downward fall speed
      vel[idx + 2] = (Math.random() - 0.5) * 0.15;

      // Color split: mostly urea with some TSP & MOP
      const rand = Math.random();
      const chosenColor = rand < 0.6 ? ureaColor : (rand < 0.85 ? tspColor : mopColor);
      col[idx] = chosenColor.r;
      col[idx + 1] = chosenColor.g;
      col[idx + 2] = chosenColor.b;
    }

    return { positions: pos, velocities: vel, colors: col, basePositions: basePos };
  }, [fertilizerType]);

  useEffect(() => {
    if (active) {
      isPlaying.current = true;
      startTime.current = 0;
      if (pointsRef.current) {
        // Reset positions
        const attr = pointsRef.current.geometry.attributes.position;
        attr.array.set(basePositions);
        attr.needsUpdate = true;
      }
    }
  }, [active, basePositions]);

  useFrame((state, delta) => {
    if (!isPlaying.current || !pointsRef.current) return;

    startTime.current += delta;
    const geom = pointsRef.current.geometry;
    const pos = geom.attributes.position.array;

    let allLanded = true;
    for (let i = 0; i < PARTICLE_COUNT; i++) {
      const idx = i * 3;
      if (pos[idx + 1] > 0.02) {
        pos[idx] += velocities[idx] * delta;
        pos[idx + 1] += velocities[idx + 1] * delta;
        pos[idx + 2] += velocities[idx + 2] * delta;
        allLanded = false;
      } else {
        pos[idx + 1] = 0.02; // Land on soil surface
      }
    }
    geom.attributes.position.needsUpdate = true;

    if (startTime.current > 3.0 || allLanded) {
      isPlaying.current = false;
      if (onComplete) onComplete();
    }
  });

  if (!active && !isPlaying.current) return null;

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          args={[positions, 3]}
          count={PARTICLE_COUNT}
          itemSize={3}
        />
        <bufferAttribute
          attach="attributes-color"
          args={[colors, 3]}
          count={PARTICLE_COUNT}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.045}
        vertexColors
        transparent
        opacity={0.9}
        sizeAttenuation
      />
    </points>
  );
}
