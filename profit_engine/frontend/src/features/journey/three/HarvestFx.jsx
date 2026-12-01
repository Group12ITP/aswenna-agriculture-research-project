import React, { useRef, useMemo, useEffect } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

const SPARKLE_COUNT = 250;

export default function HarvestFx({ active = false, onComplete }) {
  const pointsRef = useRef();
  const isPlaying = useRef(false);
  const timer = useRef(0);

  const { positions, velocities, colors } = useMemo(() => {
    const pos = new Float32Array(SPARKLE_COUNT * 3);
    const vel = new Float32Array(SPARKLE_COUNT * 3);
    const col = new Float32Array(SPARKLE_COUNT * 3);

    const goldColor = new THREE.Color('#fbbf24');
    const amberColor = new THREE.Color('#f59e0b');
    const emeraldColor = new THREE.Color('#34d399');

    for (let i = 0; i < SPARKLE_COUNT; i++) {
      const idx = i * 3;
      pos[idx] = (Math.random() - 0.5) * 2.8;
      pos[idx + 1] = 0.2 + Math.random() * 0.4; // Erupt from plants
      pos[idx + 2] = (Math.random() - 0.5) * 2.8;

      vel[idx] = (Math.random() - 0.5) * 1.2;
      vel[idx + 1] = 1.5 + Math.random() * 2.2; // Upward fountain
      vel[idx + 2] = (Math.random() - 0.5) * 1.2;

      const rand = Math.random();
      const c = rand < 0.6 ? goldColor : (rand < 0.85 ? amberColor : emeraldColor);
      col[idx] = c.r;
      col[idx + 1] = c.g;
      col[idx + 2] = c.b;
    }

    return { positions: pos, velocities: vel, colors: col };
  }, []);

  useEffect(() => {
    if (active) {
      isPlaying.current = true;
      timer.current = 0;
      if (pointsRef.current) {
        const attr = pointsRef.current.geometry.attributes.position;
        for (let i = 0; i < SPARKLE_COUNT; i++) {
          const idx = i * 3;
          attr.array[idx] = (Math.random() - 0.5) * 2.8;
          attr.array[idx + 1] = 0.2 + Math.random() * 0.4;
          attr.array[idx + 2] = (Math.random() - 0.5) * 2.8;
        }
        attr.needsUpdate = true;
      }
    }
  }, [active]);

  useFrame((_, delta) => {
    if (!isPlaying.current || !pointsRef.current) return;

    timer.current += delta;
    const geom = pointsRef.current.geometry;
    const pos = geom.attributes.position.array;

    for (let i = 0; i < SPARKLE_COUNT; i++) {
      const idx = i * 3;
      pos[idx] += velocities[idx] * delta;
      pos[idx + 1] += (velocities[idx + 1] - 1.8 * timer.current) * delta; // Gravity arc
      pos[idx + 2] += velocities[idx + 2] * delta;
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
          count={SPARKLE_COUNT}
          array={positions}
          itemSize={3}
        />
        <bufferAttribute
          attach="attributes-color"
          count={SPARKLE_COUNT}
          array={colors}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.07}
        vertexColors
        transparent
        opacity={0.9}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </points>
  );
}
