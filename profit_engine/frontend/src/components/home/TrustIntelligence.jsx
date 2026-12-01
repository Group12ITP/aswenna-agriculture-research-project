import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { motion } from 'framer-motion';
import { ShieldCheck, Award, Cpu, FileText, CheckCircle2, ArrowRight } from 'lucide-react';
import { TRUST_METRICS, TRUST_BADGES, HOME_MEDIA } from '../../data/homeMedia';

export default function TrustIntelligence({ onNavigateTab }) {
  __useUiLocale();
  return (
    <section id="trust-section" className="home-trust-section">
      {/* Background AI Data Video & Overlay */}
      <div className="home-trust-bg-media">
        <video
          src={HOME_MEDIA.aiData.video}
          poster={HOME_MEDIA.aiData.poster}
          autoPlay
          muted
          loop
          playsInline
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
        />
        <div 
          style={{
            position: 'absolute',
            inset: 0,
            background: 'radial-gradient(circle at center, rgba(5,20,14,0.7) 0%, #05140e 95%)'
          }} 
        />
      </div>

      <div className="home-trust-container">
        <div className="home-section-head">
          <span className="home-section-tag">{__uiTranslate("Scientific Rigor")}</span>
          <h2 className="home-heading-display home-section-title">{__uiTranslate(" Ground-Truth Agricultural Intelligence ")}</h2>
          <p className="home-section-sub">{__uiTranslate(" Built on 10+ years of Department of Agriculture (DOA) records and Central Bank of Sri Lanka (CBSL) statistical bulletins. ")}</p>
        </div>

        {/* 4 Animated Count-up Metric Boxes */}
        <div className="home-trust-metrics-grid">
          {__uiTranslate(TRUST_METRICS.map((m, idx) => (
            <motion.div
              key={m.label}
              className="home-trust-metric-box"
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6, delay: idx * 0.1, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="home-metric-number">
                {__uiTranslate(m.prefix || '')}{__uiTranslate(m.val)}{__uiTranslate(m.suffix || '')}
              </div>
              <div style={{ fontSize: 16, fontWeight: 700, color: '#ffffff' }}>
                {__uiTranslate(m.label)}
              </div>
              <div style={{ fontSize: 12, color: '#94a3b8', lineHeight: 1.4 }}>
                {__uiTranslate(m.sub)}
              </div>
            </motion.div>
          )))}
        </div>

        {/* 3 Research Trust Badges with Plain Language for Farmers */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 20 }}>
          {__uiTranslate(TRUST_BADGES.map((b, idx) => (
            <div
              key={b.title}
              style={{
                background: 'rgba(11, 42, 31, 0.6)',
                border: '1px solid rgba(16, 185, 129, 0.25)',
                borderRadius: 18,
                padding: '24px 22px',
                backdropFilter: 'blur(12px)',
                display: 'flex',
                flexDirection: 'column',
                gap: 8
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#10b981' }}>
                <CheckCircle2 size={18} />
                <h4 style={{ margin: 0, fontSize: 15, fontWeight: 800, color: '#ffffff' }}>
                  {__uiTranslate(b.title)}
                </h4>
              </div>
              <p style={{ margin: 0, fontSize: 13, color: '#cbd5e1', lineHeight: 1.6 }}>
                {__uiTranslate(b.desc)}
              </p>
            </div>
          )))}
        </div>

        {/* Link to Model Registry */}
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', marginTop: 36, gap: 14 }}>
          <span style={{ fontSize: 13, color: '#94a3b8' }}>{__uiTranslate(" Interested in the research benchmarks and ML diagnostics? ")}</span>
          <button
            type="button"
            className="home-btn-ghost"
            style={{ fontSize: 13, padding: '8px 18px', color: '#10b981', borderColor: 'rgba(16, 185, 129, 0.3)' }}
            onClick={() => onNavigateTab('models')}
          >
            <span>{__uiTranslate("Explore 71-Model Registry")}</span>
            <ArrowRight size={14} />
          </button>
        </div>
      </div>
    </section>
  );
}
