import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { motion } from 'framer-motion';
import { MapPin, Cpu, TrendingUp, CheckCircle, ArrowRight } from 'lucide-react';
import { HOW_IT_WORKS_STEPS, HOME_MEDIA } from '../../data/homeMedia';

export default function HowItWorks({ onNavigateTab }) {
  __useUiLocale();
  const stepIcons = [MapPin, Cpu, TrendingUp];

  return (
    <section id="how-it-works-section" className="home-how-section">
      {/* Dark Blurred Monsoon Media Backdrop */}
      <div className="home-how-bg-media">
        <video
          src={HOME_MEDIA.monsoon.video}
          poster={HOME_MEDIA.monsoon.poster}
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
            background: 'linear-gradient(180deg, #071912 0%, rgba(7,25,18,0.85) 50%, #05140e 100%)'
          }} 
        />
      </div>

      <div className="home-how-container">
        <div className="home-section-head">
          <span className="home-section-tag">{__uiTranslate("Interactive Methodology")}</span>
          <h2 className="home-heading-display home-section-title">{__uiTranslate(" How It Works in 3 Intuitive Steps ")}</h2>
          <p className="home-section-sub">{__uiTranslate(" Designed for ease of use in the field. Turn raw agronomic variables into profitable harvest decisions in under two minutes. ")}</p>
        </div>

        {/* Timeline Connecting Line & Steps Grid */}
        <div className="home-how-steps-grid">
          {__uiTranslate(HOW_IT_WORKS_STEPS.map((step, idx) => {
            const Icon = stepIcons[idx] || CheckCircle;

            return (
              <motion.div
                key={step.step}
                className="home-how-step-card"
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: '-50px' }}
                transition={{ duration: 0.6, delay: idx * 0.15, ease: [0.22, 1, 0.36, 1] }}
              >
                {/* Step Number & Icon */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div
                    style={{
                      width: 44,
                      height: 44,
                      borderRadius: 12,
                      background: 'rgba(16, 185, 129, 0.15)',
                      border: '1px solid rgba(16, 185, 129, 0.3)',
                      color: '#10b981',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center'
                    }}
                  >
                    <Icon size={22} />
                  </div>
                  <span
                    style={{
                      fontFamily: 'var(--font-heading, "Outfit", sans-serif)',
                      fontSize: 28,
                      fontWeight: 800,
                      color: 'rgba(255, 255, 255, 0.2)'
                    }}
                  >
                    {__uiTranslate(step.step)}
                  </span>
                </div>

                <h3 style={{ fontSize: 19, fontWeight: 800, color: '#ffffff', margin: 0 }}>
                  {__uiTranslate(step.title)}
                </h3>

                <p style={{ fontSize: 13.5, color: '#cbd5e1', lineHeight: 1.6, margin: 0 }}>
                  {__uiTranslate(step.desc)}
                </p>

                {/* Micro illustration badge */}
                <div style={{ marginTop: 'auto', paddingTop: 12, borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                  <span style={{ fontSize: 11.5, color: '#a3e635', fontWeight: 600 }}>
                    {__uiTranslate(idx === 0 && '⚡ 23 Crops • 25 Districts')}
                    {__uiTranslate(idx === 1 && '🤖 71 Trained ML Models')}
                    {__uiTranslate(idx === 2 && '📊 80% Conformal Margin')}
                  </span>
                </div>
              </motion.div>
            );
          }))}
        </div>

        {/* Bottom Quick Launch Link */}
        <div style={{ display: 'flex', justifyContent: 'center', marginTop: 40 }}>
          <button
            type="button"
            className="home-btn-primary"
            onClick={() => onNavigateTab('calculator')}
          >
            <span>{__uiTranslate("Start My Profit Plan Now")}</span>
            <ArrowRight size={15} />
          </button>
        </div>
      </div>
    </section>
  );
}
