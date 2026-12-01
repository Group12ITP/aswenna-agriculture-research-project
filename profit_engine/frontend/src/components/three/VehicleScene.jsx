import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useEffect } from 'react';
import { Fuel, Package, RotateCcw, ShieldCheck, Box, Compass, ExternalLink, X } from 'lucide-react';
import advisoryData from '../../data/advisory_data.json';
import { getVehicleHotspots } from '../../data/vehicleHotspots';
import { getSketchfabModel } from '../../data/sketchfabModels';
import Vehicle2DIllustration from './Vehicle2DIllustration';

export default function VehicleScene({
  vehicleId = 'dimo_batta_ht2',
  focusArea = 'default',
  fuelPrice = 315.0,
  onSelectHotspot
}) {
  __useUiLocale();
  const vehicle = advisoryData.vehicles.find(v => v.id === vehicleId) || advisoryData.vehicles[0];
  const hotspots = getVehicleHotspots(vehicle.id);
  const sketchfab = getSketchfabModel(vehicle.id);

  const [viewMode, setViewMode] = useState('3d'); // '3d' (Sketchfab Interactive) | 'blueprint' (2.5D schematic)
  const [iframeLoading, setIframeLoading] = useState(true);

  const isDiesel = (vehicle.fuel_type || '').toLowerCase().includes('diesel');
  const fuelRate = isDiesel ? fuelPrice : 360.0;

  // Auto-clear loading backdrop on model change after 2.0s or iframe onLoad
  useEffect(() => {
    setIframeLoading(true);
    const timer = setTimeout(() => {
      setIframeLoading(false);
    }, 2000);
    return () => clearTimeout(timer);
  }, [sketchfab.modelId]);

  return (
    <div className="vehicle-scene-wrapper">
      {/* Hotspot & View Mode Quick Inspector Toolbar */}
      <div className="vehicle-hotspot-toolbar">
        {/* Hotspot 1: Fuel Tank */}
        <button
          type="button"
          className={`hotspot-tab-btn ${focusArea === 'tank' ? 'active-tank' : ''}`}
          onClick={() => onSelectHotspot && onSelectHotspot(focusArea === 'tank' ? 'default' : 'tank')}
          title={__uiTranslate("Inspect Fuel Tank & Economy")}
        >
          <Fuel size={13} />
          <span>{__uiTranslate("Fuel Tank (")}{__uiTranslate(vehicle.fuel_type)}{__uiTranslate(")")}</span>
        </button>

        {/* Hotspot 2: Cargo Deck */}
        <button
          type="button"
          className={`hotspot-tab-btn ${focusArea === 'storage' ? 'active-storage' : ''}`}
          onClick={() => onSelectHotspot && onSelectHotspot(focusArea === 'storage' ? 'default' : 'storage')}
          title={__uiTranslate("Inspect Cargo Storage & Payload")}
        >
          <Package size={13} />
          <span>{__uiTranslate("Cargo Deck (")}{__uiTranslate(vehicle.payload_kg)}{__uiTranslate(" kg)")}</span>
        </button>

        {/* View Mode Toggle: 3D Model vs Blueprint */}
        <button
          type="button"
          className={`hotspot-tab-btn view-toggle-btn ${viewMode === '3d' ? 'active-3d' : 'active-blueprint'}`}
          onClick={() => {
            setViewMode(m => (m === '3d' ? 'blueprint' : '3d'));
            setIframeLoading(true);
          }}
          title={__uiTranslate(viewMode === '3d' ? 'Switch to 2.5D Schematic Blueprint' : 'Switch to Interactive 3D Model')}
        >
          {__uiTranslate(viewMode === '3d' ? <Compass size={13} /> : <Box size={13} />)}
          <span>{__uiTranslate(viewMode === '3d' ? '🎮 3D Orbit View' : '📐 Blueprint Specs')}</span>
        </button>

        {/* Reset View Button */}
        {__uiTranslate(focusArea !== 'default' && (
          <button
            type="button"
            className="hotspot-tab-btn btn-reset-hotspot"
            onClick={() => onSelectHotspot && onSelectHotspot('default')}
            title={__uiTranslate("Reset to Full Overview")}
          >
            <RotateCcw size={12} />
            <span>{__uiTranslate("Reset")}</span>
          </button>
        ))}
      </div>

      {/* Main Viewport Container */}
      <div className="vehicle-viewport-container">
        {__uiTranslate(viewMode === '3d' ? (
          <div className="sketchfab-3d-wrapper">
            {__uiTranslate(iframeLoading && (
              <div className="sketchfab-loader-backdrop">
                <div className="sketchfab-spin-indicator" />
                <span>{__uiTranslate("Loading 3D Model: ")}{__uiTranslate(vehicle.name)}{__uiTranslate("...")}</span>
              </div>
            ))}
            <iframe
              key={sketchfab.modelId}
              title={__uiTranslate(sketchfab.title)}
              src={sketchfab.embedUrl}
              className="sketchfab-3d-iframe"
              frameBorder="0"
              allow="autoplay; fullscreen; xr-spatial-tracking"
              allowFullScreen
              onLoad={() => setIframeLoading(false)}
            />

            {/* Floating HUD Spec Cards over 3D Viewport when a Hotspot is active */}
            {__uiTranslate(focusArea === 'tank' && (
              <div className="vehicle-floating-card card-fuel hud-3d-card">
                <div className="card-header">
                  <Fuel size={15} color="#d97706" />
                  <h4>{__uiTranslate(hotspots.tank.label)}</h4>
                  <button
                    type="button"
                    className="btn-card-close"
                    onClick={() => onSelectHotspot && onSelectHotspot('default')}
                    title={__uiTranslate("Close")}
                  >
                    <X size={14} />
                  </button>
                </div>
                <div className="card-body">
                  <div className="spec-row">
                    <span>{__uiTranslate("Fuel Grade:")}</span>
                    <strong>{__uiTranslate(vehicle.fuel_type)}</strong>
                  </div>
                  <div className="spec-row">
                    <span>{__uiTranslate("Fuel Price:")}</span>
                    <strong>{__uiTranslate("LKR ")}{__uiTranslate(fuelRate.toFixed(2))}{__uiTranslate(" / L")}</strong>
                  </div>
                  <div className="spec-row">
                    <span>{__uiTranslate("Practical Economy:")}</span>
                    <strong className="text-emerald">{__uiTranslate(hotspots.fuelEconomy)}</strong>
                  </div>
                </div>
              </div>
            ))}

            {__uiTranslate(focusArea === 'storage' && (
              <div className="vehicle-floating-card card-storage hud-3d-card">
                <div className="card-header">
                  <Package size={15} color="#059669" />
                  <h4>{__uiTranslate(hotspots.storage.label)}</h4>
                  <button
                    type="button"
                    className="btn-card-close"
                    onClick={() => onSelectHotspot && onSelectHotspot('default')}
                    title={__uiTranslate("Close")}
                  >
                    <X size={14} />
                  </button>
                </div>
                <div className="card-body">
                  <div className="spec-row">
                    <span>{__uiTranslate("Max Payload:")}</span>
                    <strong className="text-emerald">{__uiTranslate(vehicle.payload_kg?.toLocaleString())}{__uiTranslate(" kg")}</strong>
                  </div>
                  <div className="spec-row">
                    <span>{__uiTranslate("Cargo Volume:")}</span>
                    <strong>{__uiTranslate(hotspots.cargoVolume)}</strong>
                  </div>
                  <div className="spec-row">
                    <span>{__uiTranslate("Typical Freight:")}</span>
                    <span>{__uiTranslate(vehicle.typical_use)}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <Vehicle2DIllustration
            vehicle={vehicle}
            focusArea={focusArea}
            fuelPrice={fuelPrice}
            onSelectHotspot={onSelectHotspot}
          />
        ))}
      </div>

      {/* Footer Attribution & Metadata Bar */}
      <div className="vehicle-scene-footer-bar">
        <div className="footer-spec-badge">
          <ShieldCheck size={13} color="#059669" />
          <span>{__uiTranslate("DOA Logistics Profile: ")}{__uiTranslate(vehicle.name)}</span>
        </div>

        {__uiTranslate(viewMode === '3d' && sketchfab && (
          <div className="sketchfab-author-credit">
            <span>{__uiTranslate(" 3D Model:")}{__uiTranslate(' ')}
              <a
                href={sketchfab.modelUrl}
                target="_blank"
                rel="noopener noreferrer"
                title={__uiTranslate("View original 3D asset on Sketchfab")}
              >
                <strong>{__uiTranslate(sketchfab.title)}</strong>
              </a>{__uiTranslate(' ')}{__uiTranslate(" by")}{__uiTranslate(' ')}
              <a
                href={sketchfab.authorUrl}
                target="_blank"
                rel="noopener noreferrer"
                title={__uiTranslate("Visit author profile on Sketchfab")}
              >
                {__uiTranslate(sketchfab.author)}
              </a>
            </span>
            <ExternalLink size={10} color="#64748b" />
          </div>
        ))}
      </div>
    </div>
  );
}

