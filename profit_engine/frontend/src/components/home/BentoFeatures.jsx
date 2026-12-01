import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Calculator, Sprout, BarChart3, Truck, Leaf, ArrowRight, Sparkles, TrendingUp } from 'lucide-react';
import { BENTO_FEATURES, HOME_MEDIA } from '../../data/homeMedia';

export default function BentoFeatures({ onNavigateTab }) {
  __useUiLocale();
  const [hoveredCard, setHoveredCard] = useState(null);

  const icons = {
    calculator: Calculator,
    cost: Sprout,
    price: BarChart3,
    logistics: Truck,
    leafy: Leaf
  };

  return (
    <section id="features-section" className="home-bento-section">
      <div className="home-section-head">
        <span className="home-section-tag">{__uiTranslate("Modular Intelligence Suite")}</span>
        <h2 className="home-heading-display home-section-title">{__uiTranslate(" Engineered for Agricultural Excellence ")}</h2>
        <p className="home-section-sub">{__uiTranslate(" Explore specialized AI engines designed for smallholders, commercial growers, and agricultural officers across Sri Lanka. ")}</p>
      </div>

      <div className="home-bento-grid">
        {__uiTranslate(BENTO_FEATURES.map((item) => {
          const Icon = icons[item.id] || Sparkles;
          const isFeatured = item.isLarge;

          return (
            <motion.div
              key={item.id}
              className={`home-bento-card ${isFeatured ? 'home-bento-card-large' : ''}`}
              onMouseEnter={() => setHoveredCard(item.id)}
              onMouseLeave={() => setHoveredCard(null)}
              whileHover={{ y: -6, transition: { duration: 0.3 } }}
              style={{
                borderColor: hoveredCard === item.id ? item.accentColor : 'rgba(255, 255, 255, 0.08)'
              }}
            >
              {/* Card Header & Badges */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div 
                  style={{
                    width: isFeatured ? 54 : 44,
                    height: isFeatured ? 54 : 44,
                    borderRadius: 14,
                    background: `${item.accentColor}18`,
                    border: `1px solid ${item.accentColor}40`,
                    color: item.accentColor,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    boxShadow: `0 8px 20px -4px ${item.accentColor}30`
                  }}
                >
                  <Icon size={isFeatured ? 26 : 20} />
                </div>

                <span 
                  style={{
                    fontSize: 11,
                    fontWeight: 700,
                    padding: '3px 10px',
                    borderRadius: 999,
                    background: `${item.accentColor}15`,
                    color: item.accentColor,
                    border: `1px solid ${item.accentColor}30`
                  }}
                >
                  {__uiTranslate(item.badge)}
                </span>
              </div>

              {/* Featured Card Interactive Live Preview */}
              {__uiTranslate(isFeatured ? (
                <div style={{ margin: '24px 0', display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 24, alignItems: 'center' }}>
                  <div>
                    <h3 style={{ fontSize: 28, fontWeight: 800, color: '#ffffff', margin: '0 0 10px' }}>
                      {__uiTranslate(item.title)}
                    </h3>
                    <p style={{ fontSize: 14.5, color: '#cbd5e1', lineHeight: 1.6, margin: '0 0 20px' }}>
                      {__uiTranslate(item.blurb)}
                    </p>
                    <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                      <span style={{ fontSize: 12, background: 'rgba(255,255,255,0.06)', padding: '5px 12px', borderRadius: 8, color: '#e2e8f0' }}>{__uiTranslate(" ✓ Joint Revenue vs Cost ")}</span>
                      <span style={{ fontSize: 12, background: 'rgba(255,255,255,0.06)', padding: '5px 12px', borderRadius: 8, color: '#e2e8f0' }}>{__uiTranslate(" ✓ 3D Harvest Crates ")}</span>
                      <span style={{ fontSize: 12, background: 'rgba(255,255,255,0.06)', padding: '5px 12px', borderRadius: 8, color: '#e2e8f0' }}>{__uiTranslate(" ✓ Inter-Crop Boost ")}</span>
                    </div>
                  </div>

                  {/* Mini Interactive Preview Box */}
                  <div style={{ background: 'rgba(0,0,0,0.4)', borderRadius: 18, padding: 18, border: '1px solid rgba(255,255,255,0.1)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
                      <span style={{ fontSize: 12, color: '#94a3b8' }}>{__uiTranslate("1.0 Acre Tomato (Badulla)")}</span>
                      <span style={{ fontSize: 12, fontWeight: 700, color: '#10b981' }}>{__uiTranslate("Maha Prime")}</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 6 }}>
                      <span style={{ fontSize: 13, color: '#ffffff' }}>{__uiTranslate("Net Expected Profit")}</span>
                      <span style={{ fontSize: 24, fontWeight: 800, color: '#a3e635' }}>{__uiTranslate("Rs 638,400")}</span>
                    </div>
                    <div style={{ height: 6, width: '100%', background: 'rgba(255,255,255,0.1)', borderRadius: 3, overflow: 'hidden', margin: '8px 0' }}>
                      <div style={{ width: '74%', height: '100%', background: 'linear-gradient(90deg, #10b981, #a3e635)' }} />
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#94a3b8' }}>
                      <span>{__uiTranslate("Gross: Rs 1,020,000")}</span>
                      <span>{__uiTranslate("Total Cost: Rs 381,600")}</span>
                    </div>
                  </div>
                </div>
              ) : (
                <div style={{ margin: '16px 0' }}>
                  <h3 style={{ fontSize: 18, fontWeight: 800, color: '#ffffff', margin: '0 0 6px' }}>
                    {__uiTranslate(item.title)}
                  </h3>
                  <p style={{ fontSize: 13, color: '#94a3b8', lineHeight: 1.5, margin: 0 }}>
                    {__uiTranslate(item.blurb)}
                  </p>
                </div>
              ))}

              {/* Bottom Try CTA */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: 14, borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                <span style={{ fontSize: 12, color: '#64748b' }}>{__uiTranslate("Aswenna v2.2 Engine")}</span>
                <button
                  type="button"
                  onClick={() => onNavigateTab(item.tabId)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6,
                    background: 'none',
                    border: 'none',
                    color: item.accentColor,
                    fontSize: 13,
                    fontWeight: 700,
                    cursor: 'pointer',
                    padding: 0
                  }}
                >
                  <span>{__uiTranslate(item.ctaText)}</span>
                  <ArrowRight size={14} />
                </button>
              </div>
            </motion.div>
          );
        }))}
      </div>
    </section>
  );
}
