import React, { useRef, useMemo, useEffect } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

const DROP_COUNT = 400;

export default function WateringFx({ active = false, onComplete }) {
  const pointsRef = useRef();
  const isPlaying = useRef(false);
  const timer = useRef(0);

  const { positions, velocities, basePositions } = useMemo(() => {
    const pos = new Float32Array(DROP_COUNT * 3);
    const basePos = new Float32Array(DROP_COUNT * 3);
    const vel = new Float32Array(DROP_COUNT * 3);

    for (let i = 0; i < DROP_COUNT; i++) {
      const idx = i * 3;
      const x = (Math.random() - 0.5) * 3.4;
      const y = 1.8 + Math.random() * 1.5;
      const z = (Math.random() - 0.5) * 3.4;

      pos[idx] = x;
      pos[idx + 1] = y;
      pos[idx + 2] = z;

      basePos[idx] = x;
      basePos[idx + 1] = y;
      basePos[idx + 2] = z;

      vel[idx] = (Math.random() - 0.5) * 0.1;
      vel[idx + 1] = -3.5 - Math.random() * 2.0; // Fast rain drops
      vel[idx + 2] = (Math.random() - 0.5) * 0.1;
    }

    return { positions: pos, velocities: vel, basePositions: basePos };
  }, []);

  useEffect(() => {
    if (active) {
      isPlaying.current = true;
      timer.current = 0;
      if (pointsRef.current) {
        const attr = pointsRef.current.geometry.attributes.position;
        attr.array.set(basePositions);
        attr.needsUpdate = true;
      }
    }
  }, [active, basePositions]);

  useFrame((_, delta) => {
    if (!isPlaying.current || !pointsRef.current) return;

    timer.current += delta;
    const geom = pointsRef.current.geometry;
    const pos = geom.attributes.position.array;

    for (let i = 0; i < DROP_COUNT; i++) {
      const idx = i * 3;
      pos[idx + 1] += velocities[idx + 1] * delta;

      // Loop rain drops for 3 seconds
      if (pos[idx + 1] <= 0.05) {
        if (timer.current < 2.5) {
          pos[idx + 1] = 2.0 + Math.random() * 0.8;
          pos[idx] = (Math.random() - 0.5) * 3.4;
          pos[idx + 2] = (Math.random() - 0.5) * 3.4;
        } else {
          pos[idx + 1] = -1.0;
        }
      }
    }

    geom.attributes.position.needsUpdate = true;

    if (timer.current >= 3.0) {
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
          count={DROP_COUNT}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.045}
        color="#38bdf8"
        transparent
        opacity={0.8}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </points>
  );
}
