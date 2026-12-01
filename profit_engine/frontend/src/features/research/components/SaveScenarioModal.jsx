import React, { useState } from 'react';
import { fmtRs, fmtKg } from '../utils/format';
import { useT } from '../i18n/LanguageContext';

export default function SaveScenarioModal({
  isOpen,
  onClose,
  onSave,
  params,
  quantities,
  totalCost,
  workersNeeded,
  range,
  canSave,
  storageNotice,
}) {
  const { t } = useT();
  const [name, setName] = useState('');
  const [notes, setNotes] = useState('');
  const [error, setError] = useState(null);

  if (!isOpen) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) {
      setError(t('save_modal.name_required_error'));
      return;
    }
    if (trimmed.length > 40) {
      setError(t('save_modal.name_too_long_error'));
      return;
    }
    if (notes.length > 200) {
      setError(t('save_modal.notes_too_long_error'));
      return;
    }

    const res = onSave(trimmed, notes.trim());
    if (res && res.success === false) {
      setError(res.error || t('save_modal.save_failed_error'));
      return;
    }

    setName('');
    setNotes('');
    setError(null);
    onClose();
  };

  const seedDisplay = quantities?.seed != null ? fmtKg(quantities.seed) : t('save_modal.model_default');
  const workforceDisplay = workersNeeded != null && workersNeeded !== '-'
    ? `${workersNeeded} ${t('save_modal.workers_suffix')}`
    : quantities?.labour != null
    ? `${quantities.labour} ${t('save_modal.days_suffix')}`
    : t('save_modal.model_default');

  const rangeDisplay = range?.low != null && range?.high != null
    ? `${fmtRs(range.low, 0)} – ${fmtRs(range.high, 0)}`
    : t('save_modal.model_range');

  return (
    <div className="wireframe-modal-backdrop">
      <div className="wireframe-modal-box">
        {/* Modal Header */}
        <div className="wireframe-modal-header">
          <div className="wireframe-modal-header-left">
            <div className="wireframe-bookmark-badge">
              <svg width="22" height="22" fill="currentColor" viewBox="0 0 24 24">
                <path d="M5 3a2 2 0 00-2 2v16l9-4 9 4V5a2 2 0 00-2-2H5z" />
              </svg>
            </div>
            <div>
              <div className="wireframe-modal-title">{t('save_modal.title')}</div>
              <div className="wireframe-modal-sub">
                {t('save_modal.subtitle')}
              </div>
            </div>
          </div>
          <button
            type="button"
            className="wireframe-modal-close-btn"
            onClick={onClose}
            title={t('modal.close_aria')}
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="wireframe-modal-body">
          {error && (
            <div className="notice-card danger" style={{ padding: '0.6rem 0.85rem' }}>
              ⚠️ {error}
            </div>
          )}

          {storageNotice && (
            <div className="notice-card warning" style={{ padding: '0.6rem 0.85rem' }}>
              ℹ️ {storageNotice}
            </div>
          )}

          {/* Section 1: Scenario Details */}
          <div className="section-title-wrap">
            <span className="section-badge-num">1</span>
            <span className="section-title" style={{ fontSize: '1.05rem' }}>
              {t('save_modal.sec1_title')}
            </span>
          </div>

          <div className="wireframe-form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <label className="wireframe-form-label">{t('save_modal.name_label')}</label>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{name.length}/40</span>
            </div>
            <input
              type="text"
              required
              maxLength={40}
              autoFocus
              className="wireframe-input"
              value={name}
              onChange={(e) => {
                setName(e.target.value);
                if (error) setError(null);
              }}
              placeholder={t('save_modal.name_placeholder')}
            />
          </div>

          <div className="wireframe-form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <label className="wireframe-form-label">{t('save_modal.notes_label')}</label>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{notes.length}/200</span>
            </div>
            <textarea
              maxLength={200}
              rows={3}
              className="wireframe-textarea"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={t('save_modal.notes_placeholder')}
            />
          </div>

          {/* Section 2: Current Simulation Summary */}
          <div className="section-title-wrap" style={{ marginTop: '0.25rem' }}>
            <span className="section-badge-num">2</span>
            <span className="section-title" style={{ fontSize: '1.05rem' }}>
              {t('save_modal.sec2_title')}
            </span>
          </div>

          <div className="dark-summary-cards-grid">
            {/* Card 1: Crop */}
            <div className="dark-summary-card">
              <div className="dark-card-icon-pill">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                </svg>
              </div>
              <div className="dark-card-label">{t('save_modal.crop_label')}</div>
              <div className="dark-card-val">{t('crop.' + (params?.crop || 'Paddy'), params?.crop || 'Paddy')}</div>
            </div>

            {/* Card 2: Seed Quantity */}
            <div className="dark-summary-card">
              <div className="dark-card-icon-pill">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <circle cx="12" cy="12" r="8" strokeWidth="2" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v8" />
                </svg>
              </div>
              <div className="dark-card-label">{t('save_modal.seed_qty_label')}</div>
              <div className="dark-card-val">{seedDisplay}</div>
            </div>

            {/* Card 3: Field Size */}
            <div className="dark-summary-card">
              <div className="dark-card-icon-pill">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <rect x="3" y="3" width="18" height="18" rx="2" strokeWidth="2" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 9h18M9 21V9" />
                </svg>
              </div>
              <div className="dark-card-label">{t('save_modal.field_size_label')}</div>
              <div className="dark-card-val">{params?.area_acres || 1} {t('profile.acres_suffix')}</div>
            </div>

            {/* Card 4: Workforce */}
            <div className="dark-summary-card">
              <div className="dark-card-icon-pill">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              </div>
              <div className="dark-card-label">{t('save_modal.workforce_label')}</div>
              <div className="dark-card-val">{workforceDisplay}</div>
            </div>
          </div>

          {/* Section 3: Estimated Result */}
          <div className="section-title-wrap" style={{ marginTop: '0.25rem' }}>
            <span className="section-badge-num">3</span>
            <span className="section-title" style={{ fontSize: '1.05rem' }}>
              {t('save_modal.sec3_title')}
            </span>
          </div>

          <div className="dark-summary-cards-grid-2">
            {/* Card 1: Total Cost */}
            <div className="dark-summary-card">
              <div className="dark-card-icon-pill">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div className="dark-card-label">{t('save_modal.total_cost_label')}</div>
              <div className="dark-card-val" style={{ color: '#86efac' }}>
                {fmtRs(totalCost, 0)}
              </div>
            </div>

            {/* Card 2: Prediction Range */}
            <div className="dark-summary-card">
              <div className="dark-card-icon-pill">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
              </div>
              <div className="dark-card-label">{t('save_modal.estimated_range_label')}</div>
              <div className="dark-card-val" style={{ fontSize: '0.82rem' }}>
                {rangeDisplay}
              </div>
            </div>
          </div>

          {/* Modal Actions */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.75rem' }}>
            <button
              type="button"
              className="pill-btn"
              onClick={onClose}
              style={{ padding: '0.55rem 1.25rem' }}
            >
              {t('save_modal.cancel_btn')}
            </button>
            <button
              type="submit"
              disabled={!canSave}
              style={{
                background: canSave ? 'var(--emerald)' : '#64748b',
                color: '#ffffff',
                border: 'none',
                borderRadius: 'var(--radius-pill)',
                padding: '0.6rem 1.5rem',
                fontSize: '0.88rem',
                fontWeight: 700,
                cursor: canSave ? 'pointer' : 'not-allowed',
                boxShadow: canSave ? '0 2px 8px rgba(0, 168, 107, 0.35)' : 'none',
              }}
            >
              {t('save_modal.submit_btn')}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
