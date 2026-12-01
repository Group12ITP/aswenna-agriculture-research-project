import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Sprout, TrendingUp, Truck, CheckCircle2, DollarSign, ArrowRight, ShieldCheck } from 'lucide-react';
import { HOME_MEDIA, STORY_SCENES } from '../../data/homeMedia';

export default function FieldToMarketStory({ onNavigateTab }) {
  __useUiLocale();
  const [activeSceneIndex, setActiveSceneIndex] = useState(0);
  const currentScene = STORY_SCENES[activeSceneIndex];

  // Auto-progress preview every 6 seconds if not manually interacted with
  useEffect(() => {
    const timer = setInterval(() => {
      setActiveSceneIndex((prev) => (prev + 1) % STORY_SCENES.length);
    }, 6000);
    return () => clearInterval(timer);
  }, []);

  return (
    <section id="story-section" className="home-story-section">
      <div className="home-section-head">
        <span className="home-section-tag">{__uiTranslate("End-to-End Workflow")}</span>
        <h2 className="home-heading-display home-section-title">{__uiTranslate(" From Field to Market in 3 Intelligent Steps ")}</h2>
        <p className="home-section-sub">{__uiTranslate(" Aswenna joins pre-planting cost modeling, harvest yield projection, and multi-market wholesale arbitrage into one seamless decision loop. ")}</p>
      </div>

      <div className="home-story-container">
        {/* Left: Video Canvas Cross-fade Box */}
        <div>
          {/* Scene Switcher Navigation Tabs */}
          <div className="home-story-scene-nav">
            {__uiTranslate(STORY_SCENES.map((scene, idx) => (
              <button
                key={scene.id}
                type="button"
                className={`home-scene-tab-btn ${activeSceneIndex === idx ? 'active' : ''}`}
                onClick={() => setActiveSceneIndex(idx)}
              >
                {__uiTranslate(scene.tag)}
              </button>
            )))}
          </div>

          <div className="home-story-video-card">
            <AnimatePresence mode="wait">
              <motion.div
                key={currentScene.id}
                initial={{ opacity: 0, scale: 1.04 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
                style={{ width: '100%', height: '100%', position: 'relative' }}
              >
                <video
                  className="home-story-video-elem"
                  src={HOME_MEDIA[currentScene.videoKey].video}
                  poster={HOME_MEDIA[currentScene.videoKey].poster}
                  autoPlay
                  muted
                  loop
                  playsInline
                />
                <div 
                  style={{
                    position: 'absolute',
                    inset: 0,
                    background: 'linear-gradient(180deg, rgba(7,25,18,0.2) 0%, rgba(7,25,18,0.7) 100%)',
                    pointerEvents: 'none'
                  }}
                />

                {/* Bottom Left Metric Chip */}
                <div
                  style={{
                    position: 'absolute',
                    bottom: 20,
                    left: 20,
                    background: 'rgba(7,25,18,0.85)',
                    backdropFilter: 'blur(12px)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: 14,
                    padding: '10px 16px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12
                  }}
                >
                  <div style={{ color: '#10b981', fontWeight: 800, fontSize: 18 }}>
                    {__uiTranslate(currentScene.metricVal)}
                  </div>
                  <div>
                    <div style={{ fontSize: 11, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: 0.5 }}>
                      {__uiTranslate(currentScene.metricLabel)}
                    </div>
                    <div style={{ fontSize: 12, color: '#ffffff', fontWeight: 600 }}>
                      {__uiTranslate(currentScene.metricSub)}
                    </div>
                  </div>
                </div>
              </motion.div>
            </AnimatePresence>
          </div>
        </div>

        {/* Right: Glass Card with Live Animated Visual Mini-Widget */}
        <div 
          className="home-bento-card" 
          style={{ minHeight: '380px', justifyContent: 'flex-start', gap: 20 }}
        >
          <AnimatePresence mode="wait">
            <motion.div
              key={currentScene.id}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -16 }}
              transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
              style={{ display: 'flex', flexDirection: 'column', gap: 16 }}
            >
              <div>
                <span style={{ fontSize: 12, fontWeight: 700, color: '#10b981', textTransform: 'uppercase', letterSpacing: 1 }}>
                  {__uiTranslate(currentScene.tag)}
                </span>
                <h3 style={{ fontSize: 24, fontWeight: 800, color: '#ffffff', margin: '6px 0 10px', lineHeight: 1.25 }}>
                  {__uiTranslate(currentScene.title)}
                </h3>
                <p style={{ fontSize: 14, color: '#cbd5e1', lineHeight: 1.6, margin: 0 }}>
                  {__uiTranslate(currentScene.description)}
                </p>
              </div>

              {/* Mini Dynamic Animated Visual Component */}
              <div style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 16, padding: 16, border: '1px solid rgba(255,255,255,0.06)' }}>
                {__uiTranslate(activeSceneIndex === 0 && (
                  /* Plan: Self-drawing Cost Donut & Breakdown */
                  <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
                    <svg width="90" height="90" viewBox="0 0 100 100">
                      <circle cx="50" cy="50" r="40" stroke="rgba(255,255,255,0.08)" strokeWidth="12" fill="none" />
                      <circle cx="50" cy="50" r="40" stroke="#10b981" strokeWidth="12" strokeDasharray="140 250" fill="none" transform="rotate(-90 50 50)" />
                      <circle cx="50" cy="50" r="40" stroke="#a3e635" strokeWidth="12" strokeDasharray="60 250" strokeDashoffset="-140" fill="none" transform="rotate(-90 50 50)" />
                      <text x="50" y="55" textAnchor="middle" fill="#ffffff" fontSize="13" fontWeight="800">{__uiTranslate("80%")}</text>
                    </svg>
                    <div style={{ fontSize: 12, display: 'flex', flexDirection: 'column', gap: 4 }}>
                      <span style={{ color: '#10b981', fontWeight: 700 }}>{__uiTranslate("● Labor & Inputs (Rs 284,000)")}</span>
                      <span style={{ color: '#a3e635', fontWeight: 700 }}>{__uiTranslate("● Land Prep & Seed (Rs 86,000)")}</span>
                      <span style={{ color: '#94a3b8' }}>{__uiTranslate("80% Conformal Band: [Rs 340k - 410k]")}</span>
                    </div>
                  </div>
                ))}

                {__uiTranslate(activeSceneIndex === 1 && (
                  /* Harvest: Live Yield Counter & 3D Harvest Crates */
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <div>
                      <div style={{ fontSize: 11, color: '#94a3b8' }}>{__uiTranslate("Realized Yield Intensity")}</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#a3e635' }}>{__uiTranslate(" 6,850 kg / acre ")}</div>
                      <div style={{ fontSize: 12, color: '#34d399' }}>{__uiTranslate("▲ +14% vs Regional Average")}</div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: 11, color: '#94a3b8' }}>{__uiTranslate("Crates Required")}</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#ffffff' }}>{__uiTranslate(" 342 Boxes ")}</div>
                      <div style={{ fontSize: 12, color: '#f59e0b' }}>{__uiTranslate("Payload: 92% Dimo Batta")}</div>
                    </div>
                  </div>
                ))}

                {__uiTranslate(activeSceneIndex === 2 && (
                  /* Sell: Route Line & DEC Profit Comparison */
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                      <span style={{ color: '#94a3b8' }}>{__uiTranslate("Farmgate (Local Broker):")}</span>
                      <span style={{ color: '#cbd5e1' }}>{__uiTranslate("Rs 140/kg → Profit: Rs 340,000")}</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5, fontWeight: 700 }}>
                      <span style={{ color: '#10b981' }}>{__uiTranslate("Dambulla DEC (Direct):")}</span>
                      <span style={{ color: '#10b981' }}>{__uiTranslate("Rs 185/kg → Net Profit: Rs 592,400")}</span>
                    </div>
                    <div style={{ fontSize: 11.5, color: '#a3e635', background: 'rgba(16,185,129,0.12)', padding: '4px 8px', borderRadius: 6 }}>{__uiTranslate(" ★ Deliver direct: +Rs 252,400 (+74% extra cash) after transport fuel ")}</div>
                  </div>
                ))}
              </div>

              {/* Action Button */}
              <button
                type="button"
                className="home-btn-primary"
                style={{ width: 'fit-content', padding: '10px 24px', fontSize: 13 }}
                onClick={() => onNavigateTab(activeSceneIndex === 0 ? 'cost' : activeSceneIndex === 1 ? 'calculator' : 'price')}
              >
                <span>{__uiTranslate(activeSceneIndex === 0 ? 'Estimate Cultivation Cost' : activeSceneIndex === 1 ? 'Calculate Net Margin' : 'Forecast Market Prices')}</span>
                <ArrowRight size={14} />
              </button>
            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </section>
  );
}
