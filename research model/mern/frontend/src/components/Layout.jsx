import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { useT } from '../i18n/LanguageContext';

export default function Layout({ children, error, onClearError }) {
  const [howItWorksOpen, setHowItWorksOpen] = useState(false);
  const [dataAndMethodOpen, setDataAndMethodOpen] = useState(false);
  const location = useLocation();
  const { lang, setLang, t } = useT();

  const getPageMeta = () => {
    const path = location.pathname;
    if (path.startsWith('/budget')) {
      return {
        title: t('layout.page_budget_title'),
        subtitle: t('layout.page_budget_sub'),
      };
    }
    if (path.startsWith('/leaf-check')) {
      return {
        title: t('layout.page_leaf_title'),
        subtitle: t('layout.page_leaf_sub'),
      };
    }
    if (path.startsWith('/compare')) {
      return {
        title: t('layout.page_compare_title'),
        subtitle: t('layout.page_compare_sub'),
      };
    }
    if (path.startsWith('/insights')) {
      return {
        title: t('layout.page_insights_title'),
        subtitle: t('layout.page_insights_sub'),
      };
    }
    return {
      title: t('layout.page_sim_title'),
      subtitle: t('layout.page_sim_sub'),
    };
  };

  const pageMeta = getPageMeta();

  return (
    <div className="app-container">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand-box">
          <div className="brand-emblem">
            <svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" width="50" height="50">
              <circle cx="32" cy="32" r="30" stroke="#00a86b" strokeWidth="1.5" strokeDasharray="2 3" opacity="0.6" />
              <path d="M16 46C18 36 28 26 38 20C40 26 38 36 30 42C24 46 18 46 16 46Z" fill="#00a86b" opacity="0.85" />
              <path d="M24 38C28 28 36 18 48 14C48 22 44 30 36 36C30 40 25 39 24 38Z" fill="#34d399" />
              <path d="M30 46C30 46 34 32 46 26C45 32 40 40 33 46H30Z" fill="#a7f3d0" />
              <path d="M14 50C22 50 32 42 42 32C46 28 50 22 52 14" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" />
              <circle cx="48" cy="14" r="2.5" fill="#fde047" />
              <circle cx="42" cy="19" r="2.2" fill="#fde047" />
              <circle cx="36" cy="25" r="2" fill="#fde047" />
            </svg>
          </div>
          <div className="brand-title-sinhala">{t('app.title_sinhala')}</div>
          <div className="brand-subtitle-en">{t('app.subtitle_en')}</div>

          {/* Accessible Language Switcher in Sidebar */}
          <div className="lang-toggle-wrap" role="radiogroup" aria-label={t('app.lang_aria')}>
            <button
              type="button"
              role="radio"
              aria-checked={lang === 'en'}
              className={`lang-btn ${lang === 'en' ? 'active' : ''}`}
              onClick={() => setLang('en')}
            >
              {t('app.lang_en')}
            </button>
            <button
              type="button"
              role="radio"
              aria-checked={lang === 'si'}
              className={`lang-btn ${lang === 'si' ? 'active' : ''}`}
              onClick={() => setLang('si')}
            >
              {t('app.lang_si')}
            </button>
          </div>
        </div>

        <ul className="nav-list">
          <li>
            <NavLink
              to="/simulation"
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
              {t('nav.simulation')}
            </NavLink>
          </li>
          <li>
            <NavLink
              to="/budget"
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {t('nav.budget')}
            </NavLink>
          </li>
          <li>
            <NavLink
              to="/leaf-check"
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
              </svg>
              {t('nav.leaf_check')}
            </NavLink>
          </li>
          <li>
            <NavLink
              to="/compare"
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
              </svg>
              {t('nav.scenarios')}
            </NavLink>
          </li>
          <li>
            <NavLink
              to="/insights"
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
              </svg>
              {t('nav.insights')}
            </NavLink>
          </li>
        </ul>
      </aside>

      {/* Main Container */}
      <main className="main-content">
        <header className="page-header">
          <div className="page-header-left">
            <button className="btn-circle" onClick={() => window.history.back()} title={t('header.back')}>
              <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
              </svg>
            </button>
            <div className="title-block">
              <h1>{pageMeta.title}</h1>
              <p>{pageMeta.subtitle}</p>
            </div>
          </div>

          <div className="page-header-right">
            {/* Accessible Language Switcher in Header */}
            <div className="lang-toggle-wrap" role="radiogroup" aria-label={t('app.lang_aria')}>
              <button
                type="button"
                role="radio"
                aria-checked={lang === 'en'}
                className={`lang-btn ${lang === 'en' ? 'active' : ''}`}
                onClick={() => setLang('en')}
              >
                {t('app.lang_en')}
              </button>
              <button
                type="button"
                role="radio"
                aria-checked={lang === 'si'}
                className={`lang-btn ${lang === 'si' ? 'active' : ''}`}
                onClick={() => setLang('si')}
              >
                {t('app.lang_si')}
              </button>
            </div>

            <button className="pill-btn" onClick={() => setHowItWorksOpen(true)}>
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {t('header.how_it_works')}
            </button>

            <button className="pill-btn" id="btn-data-and-method" onClick={() => setDataAndMethodOpen(true)}>
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              {t('header.data_and_method')}
            </button>
          </div>
        </header>

        {children}
      </main>

      {/* How it Works Modal */}
      {howItWorksOpen && (
        <div className="modal-backdrop" onClick={() => setHowItWorksOpen(false)}>
          <div className="modal-dialog" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{t('modal.how_it_works_heading')}</h2>
              <button className="modal-close-btn" aria-label={t('modal.close_aria')} onClick={() => setHowItWorksOpen(false)}>&times;</button>
            </div>
            <div className="modal-body">
              <p>
                <strong>{t('modal.sec1_title')}</strong><br />
                {t('modal.sec1_text')}
              </p>
              <p>
                <strong>{t('modal.sec2_title')}</strong><br />
                {t('modal.sec2_text')}
              </p>
              <p>
                <strong>{t('modal.sec3_title')}</strong><br />
                {t('modal.sec3_text')}
              </p>
              <p>
                <strong>{t('modal.sec4_title')}</strong><br />
                {t('modal.sec4_text')}
              </p>
            </div>
            <div className="modal-footer">
              <button className="btn-primary" onClick={() => setHowItWorksOpen(false)}>{t('modal.got_it')}</button>
            </div>
          </div>
        </div>
      )}

      {/* Data and Method Modal */}
      {dataAndMethodOpen && (
        <div className="modal-backdrop" onClick={() => setDataAndMethodOpen(false)}>
          <div className="modal-dialog" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{t('modal.data_and_method_heading')}</h2>
              <button className="modal-close-btn" aria-label={t('modal.close_aria')} onClick={() => setDataAndMethodOpen(false)}>&times;</button>
            </div>
            <div className="modal-body">
              <ul style={{ paddingLeft: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.85rem', lineHeight: '1.6' }}>
                <li>
                  <strong>{t('modal.data_source_label')}</strong> {t('modal.data_source_text')}
                </li>
                <li>
                  <strong>{t('modal.models_label')}</strong> {t('modal.models_text')}
                </li>
                <li>
                  <strong>{t('modal.ranges_label')}</strong> {t('modal.ranges_text')}
                </li>
                <li>
                  <strong>{t('modal.limits_label')}</strong> {t('modal.limits_text')}
                </li>
                <li>
                  <strong>{t('modal.supplier_tiers_label')}</strong> {t('modal.supplier_tiers_text')}
                </li>
              </ul>
            </div>
            <div className="modal-footer">
              <button className="btn-primary" onClick={() => setDataAndMethodOpen(false)}>{t('modal.close_btn')}</button>
            </div>
          </div>
        </div>
      )}

      {/* Friendly Toast for Error Notices */}
      {error && (
        <div className="toast-banner">
          <span>⚠️</span>
          <span>{error}</span>
          <button
            onClick={onClearError}
            aria-label={t('nav.dismiss_error')}
            style={{ marginLeft: 'auto', background: 'none', border: 'none', color: '#fff', cursor: 'pointer', fontSize: '1.1rem' }}
          >
            &times;
          </button>
        </div>
      )}
    </div>
  );
}
