import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { motion } from 'framer-motion';
import { Calculator, ArrowRight, Sparkles, Leaf } from 'lucide-react';
import { HOME_MEDIA } from '../../data/homeMedia';

export default function FinalCta({ onNavigateTab }) {
  __useUiLocale();
  return (
    <section className="home-final-cta-section">
      {/* Background Media with Amber-Emerald Gradient Overlay */}
      <div className="home-final-cta-bg">
        <video
          src={HOME_MEDIA.sunset.video}
          poster={HOME_MEDIA.sunset.poster}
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
            background: 'linear-gradient(180deg, rgba(7,25,18,0.7) 0%, rgba(7,25,18,0.5) 50%, #030b07 100%)'
          }} 
        />
      </div>

      <div className="home-final-cta-content">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
          style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16 }}
        >
          <div className="home-hero-badge-pill" style={{ borderColor: 'rgba(245, 158, 11, 0.4)', color: '#f59e0b', background: 'rgba(245, 158, 11, 0.12)' }}>
            <Sparkles size={14} />
            <span>{__uiTranslate("Transform Your Agricultural Margin")}</span>
          </div>

          <h2 
            className="home-heading-display"
            style={{ 
              fontSize: 'clamp(36px, 5.5vw, 64px)', 
              margin: 0, 
              color: '#ffffff',
              textAlign: 'center',
              lineHeight: 1.15
            }}
          >{__uiTranslate(" Your best harvest starts with a ")}<span className="home-gold-gradient-text">{__uiTranslate("better plan.")}</span>
          </h2>

          <p 
            style={{ 
              fontSize: 'clamp(16px, 1.8vw, 20px)', 
              color: '#e2e8f0', 
              maxWidth: '680px', 
              margin: '6px 0 24px',
              lineHeight: 1.6,
              textAlign: 'center'
            }}
          >{__uiTranslate(" Join growers across Sri Lanka using algorithmic cost forecasting, wholesale price intelligence, and freight route optimization. ")}</p>

          {/* Big Glowing Primary Button */}
          <button
            type="button"
            className="home-btn-primary"
            style={{
              fontSize: '17px',
              padding: '18px 42px',
              boxShadow: '0 8px 32px rgba(16, 185, 129, 0.5), 0 0 50px rgba(245, 158, 11, 0.25)',
              transform: 'scale(1.02)'
            }}
            onClick={() => onNavigateTab('calculator')}
          >
            <Calculator size={20} />
            <span>{__uiTranslate("Open the Profit Calculator")}</span>
            <ArrowRight size={20} />
          </button>
        </motion.div>
      </div>
    </section>
  );
}
