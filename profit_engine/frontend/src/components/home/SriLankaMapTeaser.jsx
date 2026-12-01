import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { geoMercator, geoPath } from 'd3-geo';
import { MapPin, Sprout, ArrowRight, Sparkles } from 'lucide-react';
import districtGeoJson from '../../data/lk-districts.geo.json';
import { DISTRICT_TEASERS } from '../../data/homeMedia';
import { useCostStore } from '../../state/costStore';

export default function SriLankaMapTeaser({ onNavigateTab }) {
  __useUiLocale();
  const [activeDistrictId, setActiveDistrictId] = useState('Badulla');
  const setSelectedDistrict = useCostStore((s) => s.setSelectedDistrict);

  // D3 projection fitted for compact display
  const MAP_WIDTH = 380;
  const MAP_HEIGHT = 540;

  const { featureData } = useMemo(() => {
    const projection = geoMercator().fitExtent(
      [[15, 20], [MAP_WIDTH - 15, MAP_HEIGHT - 20]],
      districtGeoJson
    );
    const generator = geoPath().projection(projection);

    const data = districtGeoJson.features.map((f) => {
      const name = f.properties.name;
      const pathD = generator(f) || '';
      return { feature: f, name, pathD };
    });

    return { featureData: data };
  }, []);

  const currentTeaser = DISTRICT_TEASERS.find((d) => d.id === activeDistrictId) || DISTRICT_TEASERS[0];

  const handleStartWithDistrict = (districtName) => {
    if (setSelectedDistrict) {
      setSelectedDistrict(districtName);
    }
    onNavigateTab('calculator');
  };

  return (
    <section id="districts-section" className="home-map-section">
      <div className="home-section-head">
        <span className="home-section-tag">{__uiTranslate("National Agronomic Map")}</span>
        <h2 className="home-heading-display home-section-title">{__uiTranslate(" Interactive Sri Lanka Agrarian Map ")}</h2>
        <p className="home-section-sub">{__uiTranslate(" Hover or tap any district to explore verified Department of Agriculture crop profiles and profit potentials. ")}</p>
      </div>

      <div className="home-map-grid">
        {/* Left: Compact Interactive Polygon SVG Map */}
        <div 
          style={{ 
            background: 'rgba(11, 42, 31, 0.45)', 
            borderRadius: 24, 
            padding: 20, 
            border: '1px solid var(--home-border)',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            position: 'relative',
            overflow: 'hidden'
          }}
        >
          <svg 
            width={MAP_WIDTH} 
            height={MAP_HEIGHT} 
            viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`}
            style={{ maxWidth: '100%', height: 'auto', filter: 'drop-shadow(0 10px 20px rgba(0,0,0,0.5))' }}
          >
            {__uiTranslate(featureData.map((d) => {
              const isSelected = d.name.toLowerCase() === activeDistrictId.toLowerCase();
              return (
                <path
                  key={d.name}
                  d={d.pathD}
                  fill={isSelected ? '#10b981' : 'rgba(255, 255, 255, 0.08)'}
                  stroke={isSelected ? '#a3e635' : 'rgba(255, 255, 255, 0.18)'}
                  strokeWidth={isSelected ? 2 : 0.8}
                  style={{
                    cursor: 'pointer',
                    transition: 'all 0.25s ease'
                  }}
                  onMouseEnter={() => setActiveDistrictId(d.name)}
                  onClick={() => setActiveDistrictId(d.name)}
                >
                  <title>{__uiTranslate(d.name)}</title>
                </path>
              );
            }))}
          </svg>

          <div 
            style={{
              position: 'absolute',
              bottom: 16,
              left: 16,
              fontSize: 11,
              color: '#94a3b8',
              background: 'rgba(7,25,18,0.8)',
              padding: '4px 10px',
              borderRadius: 8,
              border: '1px solid rgba(255,255,255,0.08)'
            }}
          >{__uiTranslate(" Hover or tap district to inspect ")}</div>
        </div>

        {/* Right: Selected District Intelligence Card */}
        <div 
          className="home-bento-card" 
          style={{ minHeight: '380px', justifyContent: 'center', gap: 20 }}
        >
          <AnimatePresence mode="wait">
            <motion.div
              key={currentTeaser.id}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
              style={{ display: 'flex', flexDirection: 'column', gap: 16 }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10, background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <MapPin size={22} />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 24, fontWeight: 800, color: '#ffffff' }}>
                    {__uiTranslate(currentTeaser.name)}{__uiTranslate(" District ")}</h3>
                  <span style={{ fontSize: 12, color: '#94a3b8' }}>{__uiTranslate(" Optimal Season: ")}{__uiTranslate(currentTeaser.season)}{__uiTranslate(" • Baseline Margin: ")}<strong style={{ color: '#a3e635' }}>{__uiTranslate(currentTeaser.avgMargin)}</strong>
                  </span>
                </div>
              </div>

              <div>
                <span style={{ fontSize: 12, fontWeight: 700, color: '#10b981', textTransform: 'uppercase', letterSpacing: 0.8 }}>{__uiTranslate(" Top Performing Crops in this Agro-Ecological Zone: ")}</span>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 10 }}>
                  {__uiTranslate(currentTeaser.topCrops.map((c) => (
                    <span
                      key={c}
                      style={{
                        padding: '6px 14px',
                        borderRadius: 999,
                        background: 'rgba(255, 255, 255, 0.07)',
                        border: '1px solid rgba(255, 255, 255, 0.12)',
                        color: '#ffffff',
                        fontSize: 13,
                        fontWeight: 600,
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6
                      }}
                    >
                      <Sprout size={13} color="#10b981" />
                      {__uiTranslate(c)}
                    </span>
                  )))}
                </div>
              </div>

              <p style={{ margin: 0, fontSize: 13.5, color: '#cbd5e1', lineHeight: 1.6 }}>{__uiTranslate(" DOA historical cost records and Central Bank wholesale price indices indicate strong commercial suitability for ")}<strong>{__uiTranslate(currentTeaser.topCrops.join(', '))}</strong>{__uiTranslate(" with high regional demand at nearby Dedicated Economic Centres. ")}</p>

              <button
                type="button"
                className="home-btn-primary"
                style={{ width: 'fit-content', padding: '12px 28px', marginTop: 10 }}
                onClick={() => handleStartWithDistrict(currentTeaser.name)}
              >
                <span>{__uiTranslate("Start with ")}{__uiTranslate(currentTeaser.name)}</span>
                <ArrowRight size={15} />
              </button>
            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </section>
  );
}
