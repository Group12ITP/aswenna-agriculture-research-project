import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React, { Component, useEffect, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';

function Adviser({ state, reduced }) {
  __useUiLocale();
  const body = useRef();
  const head = useRef();
  const mouth = useRef();
  const halo = useRef();
  useFrame(({ clock, pointer }) => {
    if (reduced) return;
    const t = clock.elapsedTime;
    body.current.position.y = Math.sin(t * 1.2) * 0.045;
    head.current.rotation.y = pointer.x * 0.25 + Math.sin(t * 0.6) * 0.08;
    head.current.rotation.x = -pointer.y * 0.12;
    mouth.current.scale.y = state === 'speaking' ? 1 + Math.abs(Math.sin(t * 15)) * 4 : 1;
    halo.current.rotation.z = t * (state === 'thinking' ? 0.8 : 0.12);
  });
  const glow = state === 'listening' ? '#96f8b4' : state === 'thinking' ? '#a7a3ff' : '#5dece4';
  return <group ref={body}>
    <group ref={head} position={[0, 0.65, 0]}>
      <mesh scale={[0.72, 0.88, 0.62]}><sphereGeometry args={[0.68, 32, 24]} /><meshStandardMaterial color="#244650" metalness={0.65} roughness={0.3} /></mesh>
      <mesh position={[0, 0.02, 0.36]} scale={[0.83, 0.37, 0.23]}><sphereGeometry args={[0.5, 32, 20]} /><meshStandardMaterial color="#051a25" metalness={0.6} roughness={0.22} /></mesh>
      {__uiTranslate([-0.19, 0.19].map(x => <mesh key={x} position={[x, 0.055, 0.47]} scale={[1, 0.32, 1]}><sphereGeometry args={[0.095, 20, 12]} /><meshBasicMaterial color={glow} /></mesh>))}
      <mesh ref={mouth} position={[0, -0.22, 0.37]}><boxGeometry args={[0.17, 0.018, 0.02]} /><meshBasicMaterial color={glow} /></mesh>
      {__uiTranslate([-0.52, 0.52].map(x => <mesh key={x} position={[x, 0, 0]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.16, 0.16, 0.12, 24]} /><meshStandardMaterial color={glow} emissive={glow} emissiveIntensity={0.35} /></mesh>))}
    </group>
    <mesh position={[0, -0.12, 0]}><cylinderGeometry args={[0.16, 0.22, 0.35, 24]} /><meshStandardMaterial color="#4f777b" metalness={0.6} /></mesh>
    <mesh position={[0, -0.65, 0]} scale={[1, 0.8, 0.5]}><sphereGeometry args={[0.82, 32, 24, 0, Math.PI * 2, 0, Math.PI * 0.65]} /><meshStandardMaterial color="#163c48" metalness={0.65} roughness={0.35} /></mesh>
    <mesh position={[0, -0.48, 0.4]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.12, 0.025, 12, 32]} /><meshBasicMaterial color={glow} /></mesh>
    <mesh ref={halo} position={[0, 0.35, -0.45]}><torusGeometry args={[1.24, 0.008, 8, 96, Math.PI * 1.6]} /><meshBasicMaterial color={glow} transparent opacity={0.65} /></mesh>
    <mesh position={[0, -1.18, 0]} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[0.8, 0.84, 64]} /><meshBasicMaterial color={glow} transparent opacity={0.7} side={2} /></mesh>
  </group>;
}

class AvatarBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? <div className="adviser-fallback" aria-hidden="true">{__uiTranslate("✦")}</div> : this.props.children; }
}

export default function AdviserAvatar({ state }) {
  __useUiLocale();
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => setReduced(media.matches);
    update(); media.addEventListener('change', update);
    return () => media.removeEventListener('change', update);
  }, []);
  return <div className={`adviser-avatar is-${state}`} aria-hidden="true">
    <div className="adviser-orbit orbit-one" /><div className="adviser-orbit orbit-two" />
    <AvatarBoundary><Canvas dpr={[1, 1.5]} frameloop={reduced ? 'demand' : 'always'} camera={{ position: [0, 0.2, 4.1], fov: 43 }} fallback={<div className="adviser-fallback">{__uiTranslate("✦")}</div>}>
      <ambientLight intensity={1.5} /><directionalLight position={[3, 4, 3]} intensity={3} color="#b9ffff" /><pointLight position={[-2, 0, 2]} intensity={12} color="#47d9bd" />
      <Adviser state={state} reduced={reduced} />
    </Canvas></AvatarBoundary>
    <div className="adviser-scan" /><span className="adviser-coordinate">{__uiTranslate("ASW / 01")}</span>
  </div>;
}
