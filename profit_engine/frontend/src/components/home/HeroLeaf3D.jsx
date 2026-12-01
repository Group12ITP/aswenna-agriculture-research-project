import React, { useRef, Suspense } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

// Stylized Organic 3D Leaf Mesh
function FloatingLeaf() {
  const meshRef = useRef();
  
  // Custom curved leaf shape geometry
  const leafShape = React.useMemo(() => {
    const shape = new THREE.Shape();
    shape.moveTo(0, -1.2);
    shape.bezierCurveTo(0.7, -0.6, 1.1, 0.4, 0, 1.4);
    shape.bezierCurveTo(-1.1, 0.4, -0.7, -0.6, 0, -1.2);
    return shape;
  }, []);

  const extrudeSettings = {
    steps: 1,
    depth: 0.08,
    bevelEnabled: true,
    bevelThickness: 0.03,
    bevelSize: 0.03,
    bevelSegments: 3
  };

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (meshRef.current) {
      meshRef.current.position.y = Math.sin(t * 0.8) * 0.25;
      meshRef.current.position.x = Math.cos(t * 0.5) * 0.15;
      meshRef.current.rotation.z = Math.sin(t * 0.6) * 0.25;
      meshRef.current.rotation.y = t * 0.35;
      meshRef.current.rotation.x = Math.sin(t * 0.4) * 0.15;
    }
  });

  return (
    <group ref={meshRef} position={[2.4, 0.2, 0]} scale={[0.85, 0.85, 0.85]}>
      {/* Front primary emerald leaf */}
      <mesh rotation={[0, 0, 0]}>
        <extrudeGeometry args={[leafShape, extrudeSettings]} />
        <meshStandardMaterial
          color="#10b981"
          emissive="#065f46"
          emissiveIntensity={0.25}
          roughness={0.35}
          metalness={0.15}
          side={THREE.DoubleSide}
        />
      </mesh>
      
      {/* Secondary golden accent leaf */}
      <mesh position={[-0.4, -0.5, -0.2]} rotation={[0.2, 0.4, -0.5]} scale={[0.65, 0.65, 0.65]}>
        <extrudeGeometry args={[leafShape, extrudeSettings]} />
        <meshStandardMaterial
          color="#a3e635"
          emissive="#4d7c0f"
          emissiveIntensity={0.2}
          roughness={0.4}
          metalness={0.1}
          side={THREE.DoubleSide}
        />
      </mesh>
    </group>
  );
}

export default function HeroLeaf3D() {
  // Check prefers-reduced-motion
  if (typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    return null;
  }

  return (
    <div
      style={{
        position: 'absolute',
        top: '15%',
        right: '5%',
        width: '320px',
        height: '320px',
        pointerEvents: 'none',
        zIndex: 5,
        opacity: 0.85
      }}
      aria-hidden="true"
    >
      <Suspense fallback={null}>
        <Canvas
          camera={{ position: [0, 0, 4.5], fov: 45 }}
          gl={{ alpha: true, antialias: true }}
          style={{ width: '100%', height: '100%' }}
        >
          <ambientLight intensity={0.9} />
          <directionalLight position={[4, 5, 3]} intensity={1.5} color="#ecfdf5" />
          <pointLight position={[-3, -2, 2]} intensity={0.8} color="#f59e0b" />
          <FloatingLeaf />
        </Canvas>
      </Suspense>
    </div>
  );
}
