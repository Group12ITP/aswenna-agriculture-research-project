import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useRef, useMemo, useState, useEffect } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { OrbitControls, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';
import { motion, AnimatePresence } from 'framer-motion';
import { useJourneyStore } from '../state/journeyStore.js';
import { calculateGrowthParameters } from './GrowthStages.js';
import MorphingSoilBed from './MorphingSoilBed.jsx';
import PolytheneTunnel from './PolytheneTunnel.jsx';
import FarmerCharacter from './FarmerCharacter.jsx';
import FertilizerFx from './FertilizerFx.jsx';
import WateringFx from './WateringFx.jsx';
import HarvestFx from './HarvestFx.jsx';
import CropInstances from '../../../components/three/CropInstances.jsx';
import { Field2DFallback } from '../../../components/three/FieldScene.jsx';
import { Eye, ShieldAlert, Sparkles, RefreshCw, Sun, Umbrella, Box, Image as ImageIcon, CheckCircle, Info } from 'lucide-react';

// Cinematic stage artwork mapping (High-resolution 3D Pixar/Disney style)
const STAGE_CINEMATIC_ART = {
  4: {
    src: '/journey/stage4_prepare.jpg',
    tag: 'Mahindra 4WD Disc Harrow',
    badge: 'Tillage & Raised Bed Formation',
    desc: 'Deep 25 cm ploughing turns soil clods into crumbly, well-aerated seedbed tilth.'
  },
  5: {
    src: '/journey/stage5_plant.jpg',
    tag: 'DOA Certified Sowing',
    badge: 'Precision Furrow Planting',
    desc: 'Farmer hand-sowing from polished coconut shell bowl into moist, leveled furrow ridges.'
  },
  6: {
    src: '/journey/stage6_feed.jpg',
    tag: 'Knapsack Sprayer Broadcasting',
    badge: 'Basal / Top Dressing Application',
    desc: 'Uniform fine mist application of Urea, TSP & MOP calibrated directly to crop growth.'
  },
  7: {
    src: '/journey/stage7_water.jpg',
    tag: 'Controlled Hose Irrigation',
    badge: 'Soil Moisture & Evaporative Budget',
    desc: 'Targeted root zone watering maintains field capacity without triggering fungal splash.'
  },
  8: {
    src: '/journey/stage8_protect.jpg',
    tag: 'DOA Low-Tunnel Rain Shelter',
    badge: 'Monsoon Blight & Splash Protection',
    desc: '150-micron UV-stabilized polythene tunnel on galvanized steel hoops shields crops from deluge.'
  },
  9: {
    src: '/journey/stage9_harvest.jpg',
    tag: 'Field Produce Curing & Packing',
    badge: 'Burlap Gunny & Red Mesh Bagging',
    desc: 'Sun-cured bulbs and produce packed into aerated 25 kg red leno bags to prevent transit rot.'
  },
  10: {
    src: '/journey/stage9_harvest.jpg',
    tag: 'Commercial Market Batch',
    badge: 'Dedicated Economic Centre Logistics',
    desc: 'Graded commercial produce dispatched to wholesale market terminals.'
  },
  11: {
    src: '/journey/stage5_plant.jpg',
    tag: 'Complete Seasonal Roadmap',
    badge: 'DOA Agronomic Lifecycle Plan',
    desc: 'From primary tillage to market delivery, fully synchronized to your calendar.'
  }
};

/**
 * Smooth Camera Controller that transitions between stage-specific viewpoints
 */
function CameraRig({ currentStage }) {
  const { camera } = useThree();
  const targetPos = useMemo(() => {
    switch (currentStage) {
      case 4: return new THREE.Vector3(3.2, 2.4, 3.2);
      case 5: return new THREE.Vector3(2.6, 2.8, 2.6);
      case 6: return new THREE.Vector3(3.6, 3.0, 3.6);
      case 7: return new THREE.Vector3(4.0, 3.2, 4.0);
      case 8: return new THREE.Vector3(2.8, 2.2, 2.8);
      case 9: return new THREE.Vector3(4.4, 3.4, 4.4);
      default: return new THREE.Vector3(3.8, 3.0, 3.8);
    }
  }, [currentStage]);

  useFrame((_, delta) => {
    camera.position.lerp(targetPos, Math.min(1.0, delta * 3.0));
  });

  return null;
}

/**
 * Inner 3D Field Scene (WebGL Sandbox)
 */
function FieldSceneInner({
  crop,
  daysSincePlanting,
  currentStage,
  acreage,
  soilTilthOverride,
  showTunnel,
  inspectPests,
  fertilizing,
  fertilizerType,
  onFertilizerComplete,
  isWatering,
  onWateringComplete,
  isHarvestCelebrating,
  onHarvestCelebrateComplete,
  farmerActionOverride = null
}) {
  __useUiLocale();
  const growth = useMemo(() => {
    return calculateGrowthParameters({
      crop,
      daysSincePlanting,
      currentStage,
      soilTilthOverride,
      inspectPests
    });
  }, [crop, daysSincePlanting, currentStage, soilTilthOverride, inspectPests]);

  const activeFarmerAction = useMemo(() => {
    if (farmerActionOverride) return farmerActionOverride;
    if (fertilizing) return 'feed';
    if (isWatering) return 'water';
    if (isHarvestCelebrating) return 'harvest';
    switch (currentStage) {
      case 4: return 'prepare';
      case 5: return 'plant';
      case 6: return 'feed';
      case 7: return 'water';
      case 8: return 'protect';
      case 9: return 'harvest';
      default: return 'idle';
    }
  }, [currentStage, fertilizing, isWatering, isHarvestCelebrating, farmerActionOverride]);

  return (
    <>
      <CameraRig currentStage={currentStage} />
      
      {/* Lighting */}
      <ambientLight intensity={0.7} color="#ecfdf5" />
      <directionalLight
        position={[6, 9, 5]}
        intensity={1.4}
        castShadow
        shadow-mapSize={[1024, 1024]}
        color="#fef08a"
      />
      <directionalLight position={[-5, 4, -4]} intensity={0.45} color="#bae6fd" />

      {/* 1. Dynamic Soil Bed (furrows / raised beds / flooded) */}
      <MorphingSoilBed
        soilType={growth.soilType}
        hasWaterLayer={growth.hasWaterLayer}
        waterOpacity={growth.waterOpacity}
        size={3.6}
      />

      {/* 2. Living Crop Instances */}
      {__uiTranslate(growth.plantScale > 0 && (
        <group position={[0, 0, 0]}>
          <CropInstances
            crop={crop}
            acreage={acreage}
            yieldFactor={growth.isHarvestReady ? 1.2 : (growth.pestDamage > 0.5 ? 0.8 : 1.0)}
          />
        </group>
      ))}

      {/* 3. Polythene Rain Shelter Tunnel */}
      <PolytheneTunnel visible={showTunnel} width={2.9} length={3.4} height={1.35} />

      {/* 4. Animated Sri Lankan Farmer Character */}
      <FarmerCharacter
        action={activeFarmerAction}
        position={[1.1, 0, 0.4]}
        rotation={[0, -Math.PI / 4, 0]}
      />

      {/* 5. Particle Effects */}
      <FertilizerFx
        active={fertilizing}
        fertilizerType={fertilizerType}
        onComplete={onFertilizerComplete}
      />

      <WateringFx
        active={isWatering}
        onComplete={onWateringComplete}
      />

      <HarvestFx
        active={isHarvestCelebrating}
        onComplete={onHarvestCelebrateComplete}
      />

      {/* Contact Shadow under pedestal */}
      <ContactShadows
        position={[0, -0.32, 0]}
        opacity={0.5}
        scale={6.5}
        blur={1.8}
        far={2.5}
        color="#062e22"
      />

      <OrbitControls
        enablePan={false}
        enableZoom={true}
        minDistance={2.0}
        maxDistance={8.0}
        maxPolarAngle={Math.PI / 2 - 0.05}
        dampingFactor={0.06}
      />
    </>
  );
}

/**
 * Main Persistent 3D Field Component with Dual-Mode Experience:
 * 1. Cinematic 3D Showcase (matching user reference artwork)
 * 2. Interactive 3D Sandbox (Three.js WebGL canvas with orbit controls)
 */
export default function PersistentField({
  crop: propCrop,
  stage: propStage,
  daysSincePlanting: propDays,
  tilth: propTilth,
  soilTilthOverride = null,
  forceTunnel = null,
  isFertilizing = false,
  onFertilizerComplete = null,
  isWatering = false,
  onWateringComplete = null,
  isHarvestCelebrating = false,
  onHarvestCelebrateComplete = null,
  inspectPests: propInspectPests = null,
  farmerAction: propFarmerAction = null
}) {
  __useUiLocale();
  const storeCrop = useJourneyStore(s => s.selectedCrop);
  const storeStage = useJourneyStore(s => s.currentStage);
  const storeDays = useJourneyStore(s => s.daysSincePlanting);
  const acreage = useJourneyStore(s => s.acreage);
  const selectedScenario = useJourneyStore(s => s.selectedScenario);
  const fertilizerType = useJourneyStore(s => s.fertilizerType);

  const selectedCrop = propCrop || storeCrop;
  const currentStage = propStage !== undefined ? propStage : storeStage;
  const daysSincePlanting = propDays !== undefined ? propDays : storeDays;
  const effectiveTilth = soilTilthOverride || propTilth;

  // Dual view mode: 'cinematic' (default, matching user reference) vs 'sandbox' (Three.js 3D)
  const [viewMode, setViewMode] = useState('cinematic'); // 'cinematic' | 'sandbox'
  const [hasWebGL, setHasWebGL] = useState(true);
  const [inspectPests, setInspectPests] = useState(false);
  const [localTunnel, setLocalTunnel] = useState(selectedScenario === 'off_season' || currentStage === 8);

  const effectiveInspectPests = propInspectPests !== null ? propInspectPests : inspectPests;
  const activeArt = STAGE_CINEMATIC_ART[currentStage] || STAGE_CINEMATIC_ART[5];

  useEffect(() => {
    if (forceTunnel !== null) {
      setLocalTunnel(forceTunnel);
    } else {
      setLocalTunnel(selectedScenario === 'off_season' || currentStage === 8);
    }
  }, [selectedScenario, forceTunnel, currentStage]);

  useEffect(() => {
    try {
      const canvas = document.createElement('canvas');
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      setHasWebGL(!!gl);
    } catch {
      setHasWebGL(false);
    }
  }, []);

  return (
    <div className="persistent-field-container">
      {/* ================= View 1: Cinematic 3D Showcase (User Reference Style) ================= */}
      {__uiTranslate(viewMode === 'cinematic' ? (
        <div className="cinematic-showcase-view" style={{ position: 'relative', width: '100%', height: '100%', overflow: 'hidden' }}>
          {/* Main Visual Image */}
          <motion.img
            key={`${currentStage}_${localTunnel}`}
            src={activeArt.src}
            alt={__uiTranslate(activeArt.tag)}
            initial={{ opacity: 0.8, scale: 1.02 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4 }}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              objectPosition: 'center',
              display: 'block'
            }}
          />

          {/* Vignette & Soft Gradient Scrims */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: 'linear-gradient(to top, rgba(15, 23, 42, 0.72) 0%, rgba(15, 23, 42, 0.1) 45%, rgba(15, 23, 42, 0.4) 100%)',
              pointerEvents: 'none'
            }}
          />

          {/* Top Left: Stage Technique Badge */}
          <div style={{ position: 'absolute', top: 14, left: 14, zIndex: 5 }}>
            <div style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 12px',
              borderRadius: '9999px',
              background: 'rgba(255, 255, 255, 0.95)',
              backdropFilter: 'blur(8px)',
              boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
              border: '1px solid rgba(255,255,255,0.6)'
            }}>
              <Sparkles size={13} style={{ color: '#059669' }} />
              <span style={{ fontSize: '11px', fontWeight: 800, color: '#0f172a' }}>
                {__uiTranslate(activeArt.tag)}
              </span>
            </div>
          </div>

          {/* Bottom Info Card Overlay */}
          <div style={{
            position: 'absolute',
            bottom: 54,
            left: 14,
            right: 14,
            zIndex: 5,
            padding: '12px 14px',
            borderRadius: '14px',
            background: 'rgba(15, 23, 42, 0.82)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            color: '#ffffff'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '3px' }}>
              <span style={{ fontSize: '12px', fontWeight: 700, color: '#6ee7b7' }}>
                {__uiTranslate(activeArt.badge)}
              </span>
              <span style={{ fontSize: '10px', color: '#94a3b8' }}>{__uiTranslate(" Day ")}{__uiTranslate(daysSincePlanting)}{__uiTranslate(" • ")}{__uiTranslate(acreage)} {__uiTranslate(acreage === 1 ? 'Acre' : 'Acres')}
              </span>
            </div>
            <p style={{ margin: 0, fontSize: '11px', color: '#e2e8f0', lineHeight: 1.45 }}>
              {__uiTranslate(activeArt.desc)}
            </p>
          </div>
        </div>
      ) : (
        /* ================= View 2: Interactive 3D Sandbox (Three.js Orbit Canvas) ================= */
        hasWebGL ? (
          <Canvas
            shadows
            camera={{ position: [3.8, 3.0, 3.8], fov: 42 }}
            className="persistent-field-canvas"
          >
            <FieldSceneInner
              crop={selectedCrop}
              daysSincePlanting={daysSincePlanting}
              currentStage={currentStage}
              acreage={acreage}
              soilTilthOverride={effectiveTilth}
              showTunnel={localTunnel}
              inspectPests={effectiveInspectPests}
              fertilizing={isFertilizing}
              fertilizerType={fertilizerType}
              onFertilizerComplete={onFertilizerComplete}
              isWatering={isWatering}
              onWateringComplete={onWateringComplete}
              isHarvestCelebrating={isHarvestCelebrating}
              onHarvestCelebrateComplete={onHarvestCelebrateComplete}
              farmerActionOverride={propFarmerAction}
            />
          </Canvas>
        ) : (
          <Field2DFallback crop={selectedCrop} acreage={acreage} yieldFactor={1.0} />
        )
      ))}

      {/* Floating Canvas Quick Controls Bar */}
      <div className="field-floating-controls">
        {/* Status Chip */}
        <div className="field-status-chip">
          <span className="field-status-dot" />
          <span className="field-status-text">
            {__uiTranslate(selectedCrop)}{__uiTranslate(" • Stage ")}{__uiTranslate(currentStage)}{__uiTranslate(": Day ")}{__uiTranslate(daysSincePlanting)}
          </span>
        </div>

        {/* Action & Mode Switcher Buttons */}
        <div className="field-action-buttons">
          {/* Mode Switcher: Cinematic Artwork vs 3D Interactive Orbit */}
          <button
            type="button"
            onClick={() => setViewMode(viewMode === 'cinematic' ? 'sandbox' : 'cinematic')}
            className={`field-btn ${viewMode === 'sandbox' ? 'active' : ''}`}
            title={__uiTranslate("Toggle between Cinematic 3D Visual and 360-degree Orbit Sandbox")}
          >
            {__uiTranslate(viewMode === 'cinematic' ? <Box size={14} /> : <ImageIcon size={14} />)}
            <span>{__uiTranslate(viewMode === 'cinematic' ? '3D Orbit' : 'Cinematic')}</span>
          </button>

          {/* Rain Shelter Toggle */}
          <button
            type="button"
            onClick={() => setLocalTunnel(!localTunnel)}
            className={`field-btn ${localTunnel ? 'active' : ''}`}
            title={__uiTranslate("Toggle Polythene Rain Shelter (Off-season protection)")}
          >
            <Umbrella size={14} />
            <span>{__uiTranslate(localTunnel ? 'Shelter On' : 'Rain Shelter')}</span>
          </button>

          {/* Foliage Inspection Toggle */}
          {__uiTranslate(currentStage >= 6 && (
            <button
              type="button"
              onClick={() => setInspectPests(!inspectPests)}
              className={`field-btn ${inspectPests ? 'active danger' : ''}`}
              title={__uiTranslate("Inspect foliage for pest damage symptoms")}
            >
              <ShieldAlert size={14} />
              <span>{__uiTranslate(inspectPests ? 'Pests Visible' : 'Inspect')}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
