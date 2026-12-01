import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { X, Play, ShieldCheck, Cpu, ArrowRight } from 'lucide-react';
import { HOME_MEDIA } from '../../data/homeMedia';

export default function HeroVideoModal({ isOpen, onClose, onLaunchCalculator }) {
  __useUiLocale();
  if (!isOpen) return null;

  return (
    <div 
      className="modal-overlay" 
      onClick={onClose}
      style={{ zIndex: 1000 }}
      role="dialog"
      aria-modal="true"
    >
      <div 
        className="modal-card" 
        onClick={(e) => e.stopPropagation()}
        style={{ 
          maxWidth: '820px', 
          background: '#071912', 
          border: '1px solid rgba(16, 185, 129, 0.3)',
          color: '#ffffff'
        }}
      >
        <div 
          className="modal-header"
          style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.08)' }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{ width: 34, height: 34, borderRadius: 8, background: 'rgba(16, 185, 129, 0.15)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#10b981' }}>
              <Play size={18} />
            </div>
            <div>
              <h3 style={{ margin: 0, fontSize: 17, color: '#ffffff' }}>{__uiTranslate("How Aswenna AI Works")}</h3>
              <span style={{ fontSize: 12, color: '#94a3b8' }}>{__uiTranslate("10+ Years of Sri Lankan Agricultural Machine Learning")}</span>
            </div>
          </div>
          <button 
            type="button" 
            className="modal-close-btn"
            onClick={onClose}
            aria-label={__uiTranslate("Close video modal")}
            style={{ color: '#94a3b8' }}
          >
            <X size={20} />
          </button>
        </div>

        <div className="modal-body" style={{ padding: 24, gap: 18 }}>
          {/* Video Player Box */}
          <div style={{ position: 'relative', width: '100%', aspectRatio: '16/9', borderRadius: 16, overflow: 'hidden', background: '#000000', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
            <video
              src={HOME_MEDIA.aiData.video}
              poster={HOME_MEDIA.aiData.poster}
              controls
              autoPlay
              playsInline
              style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            >{__uiTranslate(" Your browser does not support the video tag. ")}</video>
          </div>

          {/* Quick Explainer Narrative */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
            <div style={{ background: 'rgba(255, 255, 255, 0.04)', padding: 14, borderRadius: 12, border: '1px solid rgba(255, 255, 255, 0.06)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#10b981', fontSize: 13, fontWeight: 700, marginBottom: 4 }}>
                <Cpu size={14} />
                <span>{__uiTranslate("Dual Engine Intelligence")}</span>
              </div>
              <p style={{ margin: 0, fontSize: 12.5, color: '#cbd5e1', lineHeight: 1.5 }}>{__uiTranslate(" Combines the Department of Agriculture (DOA) ExtraTrees Cost Estimator ($R^2=0.93$) with the Central Bank (CBSL) 32-commodity multi-horizon price forecaster. ")}</p>
            </div>

            <div style={{ background: 'rgba(255, 255, 255, 0.04)', padding: 14, borderRadius: 12, border: '1px solid rgba(255, 255, 255, 0.06)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#f59e0b', fontSize: 13, fontWeight: 700, marginBottom: 4 }}>
                <ShieldCheck size={14} />
                <span>{__uiTranslate("80% Conformal Protection")}</span>
              </div>
              <p style={{ margin: 0, fontSize: 12.5, color: '#cbd5e1', lineHeight: 1.5 }}>{__uiTranslate(" Every forecast gives you statistically verified high-and-low bands so you plan for both average seasons and adverse market swings. ")}</p>
            </div>
          </div>
        </div>

        <div 
          className="modal-footer"
          style={{ borderTop: '1px solid rgba(255, 255, 255, 0.08)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
        >
          <button
            type="button"
            className="home-btn-ghost"
            style={{ fontSize: 13, padding: '8px 16px' }}
            onClick={onClose}
          >{__uiTranslate(" Close ")}</button>

          <button
            type="button"
            className="home-btn-primary"
            style={{ fontSize: 13, padding: '9px 20px' }}
            onClick={() => {
              onClose();
              if (onLaunchCalculator) onLaunchCalculator();
            }}
          >
            <span>{__uiTranslate("Try Profit Calculator")}</span>
            <ArrowRight size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}
