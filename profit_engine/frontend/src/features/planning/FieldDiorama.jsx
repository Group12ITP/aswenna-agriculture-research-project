import { useMemo } from 'react';
import { Canvas } from '@react-three/fiber';
import { Line, OrbitControls } from '@react-three/drei';
import { Shape } from 'three';
import StylizedCropPlant from '../../components/three/StylizedCropPlant';
import { getCropConfig } from '../../components/three/crops/registry';
import { plotColors } from './PlanningMap';

function shapeOf(points) {
  const shape = new Shape();
  points.forEach(([x, z], index) => index ? shape.lineTo(x, -z) : shape.moveTo(x, -z));
  shape.closePath();
  return shape;
}

function plantingPositions(points) {
  const xs = points.map(([x]) => x);
  const zs = points.map(([, z]) => z);
  const left = Math.min(...xs);
  const top = Math.min(...zs);
  const width = Math.max(...xs) - left;
  const depth = Math.max(...zs) - top;
  const columns = Math.max(1, Math.round(width / 0.67));
  const rows = Math.max(1, Math.round(depth / 0.67));
  const scale = Math.min(0.84, width / columns * 1.27, depth / rows * 1.27);
  const plants = [];
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      const x = left + (column + 0.5) * width / columns;
      const z = top + (row + 0.5) * depth / rows;
      let inside = false;
      for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
        const [ax, az] = points[i];
        const [bx, bz] = points[j];
        if ((az > z) !== (bz > z) && x < ax + (bx - ax) * (z - az) / (bz - az)) inside = !inside;
      }
      if (inside) plants.push({ x, z, scale });
    }
  }
  return plants;
}

const sections = ['#865538', '#ac7347'];

export default function FieldDiorama({ outline, plots, label, fallback }) {
  const scene = useMemo(() => ({
    outline: shapeOf(outline),
    plots: plots.map(({ crop, points }) => ({ crop, shape: shapeOf(points), plants: plantingPositions(points),
      rim: [...points, points[0]].map(([x, z]) => [x, 0.012, z]) })),
  }), [outline, plots]);
  return <div className="three-canvas-container diorama-view planning-diorama" role="img" aria-label={label}>
    <Canvas fallback={fallback} frameloop="demand" dpr={[1, 1.5]} shadows
      camera={{ position: [5.2, 5.4, 6.1], fov: 37 }} gl={{ antialias: true }}>
      <ambientLight intensity={0.75} />
      <hemisphereLight args={['#ffffff', '#3e2723', 0.4]} />
      <directionalLight position={[5, 8, 6]} intensity={1.5} castShadow shadow-mapSize={[1024, 1024]} shadow-bias={-0.0002} />
      <directionalLight position={[-5, 4, -4]} intensity={0.45} color="#a7f3d0" />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.35, 0]} castShadow receiveShadow>
        <extrudeGeometry args={[scene.outline, { depth: 0.35, bevelEnabled: false }]} />
        <meshStandardMaterial color="#805739" roughness={0.95} />
      </mesh>
      {scene.plots.map(({ crop, shape, plants, rim }, index) => {
        const config = getCropConfig(crop);
        return <group key={crop}>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.004, 0]} receiveShadow>
            <shapeGeometry args={[shape]} />
            <meshStandardMaterial color={sections[index % sections.length]} roughness={0.9} />
          </mesh>
          {scene.plots.length > 1 && <Line points={rim} color={plotColors[index]} lineWidth={2} />}
          {plants.map(({ x, z, scale }, i) => <group key={i} position={[x, 0, z]} scale={scale} rotation={[0, i * 2.4, 0]}>
            <mesh position={[0, 0.027, 0]} scale={[0.94, 0.22, 0.8]} receiveShadow>
              <sphereGeometry args={[0.30, 12, 8]} />
              <meshStandardMaterial color={config.groundColor || '#653d24'} roughness={0.96} />
            </mesh>
            <StylizedCropPlant crop={crop} cropConfig={config} randomSeed={i} />
          </group>)}
        </group>;
      })}
      <OrbitControls enablePan={false} enableZoom={false} minPolarAngle={0.25} maxPolarAngle={Math.PI / 2.15} />
    </Canvas>
  </div>;
}
